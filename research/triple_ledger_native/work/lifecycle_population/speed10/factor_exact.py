"""Exact original ridge solve using its LAPACK factor once per equal geometry.
Use dpotrf/dpotrs, the same upper-triangle positive-definite solver as solve.
Preserve separate targets/weights and existing Speed9 inverse memoization.
"""
from pathlib import Path
import hashlib,os
from collections import OrderedDict,Counter
import threading
import numpy as np
from scipy.linalg.lapack import dpotrf,dpotrs,dpocon
STATS=Counter()
PINS={'original_r99_research.py':'e0d4097d99a3c9c0714b173a531d92c958489e90316ae3ea54ea8735e004d52a',
      'research.py':'925732672c40c3ee81c250d0460be00856117c55bde43eec3ff81f872a8fcb96'}
def install():
    from prior_cache import PriorCache
    from scipy.linalg import solve
    oldfit=PriorCache.fit;oldinv=PriorCache._inverse
    parity=os.getenv('TL_SPEED10_FACTOR_PARITY')=='1'
    cache=OrderedDict();size=0;inverses=OrderedDict();inv_size=0;cap=32*1024*1024;lock=threading.RLock();qualified={}
    def fact(X,reg):
        nonlocal size
        if X.dtype!=np.dtype('f4') or X.ndim!=2 or X.nbytes>cap//4 or not np.isfinite(X).all():return None
        key=(X.shape,X.dtype.str,X.strides,type(reg),reg,X.tobytes())
        with lock:
            row=cache.get(key)
            if row is not None:cache.move_to_end(key);STATS['factor_hits']+=1;return row[0]
        G=(X.T@X).astype('f8');G.flat[::len(G)+1]+=reg;G[0,0]-=reg-1
        if not np.isfinite(G).all():return None
        c,info=dpotrf(G,lower=0)
        if info:return None
        # Same numerical domain guard: defer to original solve for suspicious conditioning.
        rcond,info=dpocon(c,np.linalg.norm(G,1),uplo='U')
        if info or not np.isfinite(rcond) or rcond<=np.finfo('f8').eps:return None
        n=X.nbytes+c.nbytes;STATS['factor_misses']+=1
        if n<=cap:
            with lock:
                if key in cache:return cache[key][0]
                while size+n>cap:
                    _,(_,nn)=cache.popitem(last=False);size-=nn
                cache[key]=(c,n);size+=n;STATS['max_bytes']=max(STATS['max_bytes'],size)
        return c
    def fit(self,key,fn,X,Y,reg=100,*,inverse=False):
        file=Path(fn.__code__.co_filename) if hasattr(fn,'__code__') else None
        if fn not in qualified:
            qualified[fn]=bool(file and file.name in PINS and file.is_file() and hashlib.sha256(file.read_bytes()).hexdigest()==PINS[file.name] and fn.__name__=='fit')
        if not qualified[fn]:return oldfit(self,key,fn,X,Y,reg,inverse=inverse)
        def f(x,y,r):
            c=fact(x,r)
            if c is None:return fn(x,y,r)
            rhs=(x.T@y)
            # R99 explicitly casts to f8; R61 solve promotes the RHS against G.
            rhs=rhs.astype('f8',copy=False)
            w,info=dpotrs(c,rhs,lower=0)
            if info:return fn(x,y,r)
            w=w.astype('f4')
            if parity:
                ref=fn(x,y,r)
                if w.dtype!=ref.dtype or w.shape!=ref.shape or w.tobytes()!=ref.tobytes():raise AssertionError('Exact ridge factor parity failed')
                STATS['weight_parity']+=1
            STATS['native_weight_solves']+=1;return w
        return oldfit(self,key,f,X,Y,reg,inverse=inverse)
    def inverse(self,X,reg):
        nonlocal inv_size
        if X.dtype!=np.dtype('f4') or X.ndim!=2 or X.nbytes>cap//4:return oldinv(self,X,reg)
        key=(X.shape,X.dtype.str,X.strides,type(reg),reg,X.tobytes())
        with lock:
            row=inverses.get(key)
            if row is not None:
                inverses.move_to_end(key);STATS['inverse_hits']+=1
                if parity:
                    ref=oldinv(self,X,reg)
                    if row[0].tobytes()!=ref.tobytes():raise AssertionError('Exact inverse cache parity failed')
                    STATS['inverse_parity']+=1
                return row[0]
        c=fact(X,reg)
        if c is None:return oldinv(self,X,reg)
        v,info=dpotrs(c,np.eye(len(c)),lower=0)
        if info:return oldinv(self,X,reg)
        if parity:
            ref=oldinv(self,X,reg)
            if v.tobytes()!=ref.tobytes():raise AssertionError('Exact inverse factor parity failed')
            STATS['inverse_parity']+=1
        STATS['native_inverse_solves']+=1
        v.flags.writeable=False;n=X.nbytes+v.nbytes
        if n<=cap:
            with lock:
                if key in inverses:return inverses[key][0]
                while inv_size+n>cap:
                    _,(_,nn)=inverses.popitem(last=False);inv_size-=nn
                inverses[key]=(v,n);inv_size+=n;STATS['inverse_max_bytes']=max(STATS['inverse_max_bytes'],inv_size)
        return v
    PriorCache.fit=fit;PriorCache._inverse=inverse
    return STATS

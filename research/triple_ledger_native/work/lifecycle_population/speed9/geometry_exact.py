"""Share only target-independent inverse geometry, never fitted weights or labels.
Bounded exact cache retains full source X bytes, dtype, strides, shape and ridge
penalty. The original solver is called on every miss; no rank-update rounding.
"""
from collections import OrderedDict,Counter
import threading,hashlib,inspect,os
from pathlib import Path
import numpy as np
STATS=Counter()
def install():
    from prior_cache import PriorCache
    if hashlib.sha256(Path(inspect.getfile(PriorCache)).read_bytes()).hexdigest()!='383b91832a0db8f199fa1b5ab8a09b23d9f70a2effff98ab4b3dde03e9c92e66':raise RuntimeError('Unqualified prior cache')
    old=PriorCache._inverse
    cap=32*1024*1024; cache=OrderedDict();size=0;lock=threading.RLock()
    parity=os.getenv('TL_SPEED9_GEOMETRY_PARITY')=='1'
    def inverse(self,X,reg):
        nonlocal size
        if X.nbytes>cap//4:
            STATS['oversize']+=1;return old(X,reg)
        k=(X.shape,X.dtype.str,X.strides,type(reg),reg,X.tobytes())
        with lock:
            if k in cache:
                v,n=cache[k];cache.move_to_end(k);STATS['hits']+=1
                if parity:np.testing.assert_array_equal(v,old(X,reg))
                return v
            STATS['misses']+=1
        v=old(X,reg);v.flags.writeable=False;n=X.nbytes+v.nbytes
        if n<=cap:
            with lock:
                if k in cache:return cache[k][0]
                while size+n>cap:
                    _,(_,nn)=cache.popitem(last=False);size-=nn
                cache[k]=(v,n);size+=n
                STATS['max_bytes']=max(STATS['max_bytes'],size)
        return v
    PriorCache._inverse=inverse
    return STATS

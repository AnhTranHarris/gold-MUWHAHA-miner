"""Exact singleton V16 inference packet: independent heads, same original arithmetic.
No quote batching or new causal authority; unsupported call shapes use original.
"""
from collections import Counter
import ctypes as C
import hashlib, inspect, pathlib
import numpy as np
from .v16_state_packet import native
STATS=Counter()

def _pin(fn, expected):
    if hashlib.sha256(pathlib.Path(inspect.getfile(fn)).read_bytes()).hexdigest()!=expected:
        raise RuntimeError('WU43 V16 frozen source identity changed')

def install_one(owner, verify=False):
    from v16_source import OriginalV16, RATE
    from v16_frozen_domain import FrozenV16Domain, original_frozen_mask
    from lightgbm.basic import _LIB, _safe_call
    original=owner.static
    method=getattr(original,'__func__',None)
    if method not in (OriginalV16.static,FrozenV16Domain.static):
        raise TypeError(('WU43 V16 unqualified static owner',type(owner).__name__,getattr(method,'__module__',None)))
    frozen=method is FrozenV16Domain.static
    _pin(OriginalV16.static,'8c12240b41fa6f16914bf944b0a29a7221b8d108b7ec08b02238d979c55bad14')
    _pin(owner.r['statefeat'],'e0d4097d99a3c9c0714b173a531d92c958489e90316ae3ea54ea8735e004d52a')
    if frozen: _pin(FrozenV16Domain.static,'3a942562867c69dba963946bcc8f60934edf88beaef42eda2087c9f422012978')
    treefn=_LIB.LGBM_BoosterPredictForMat
    treefn.argtypes=[C.c_void_p,C.c_void_p,C.c_int,C.c_int32,C.c_int32,C.c_int,C.c_int,C.c_int,C.c_int,C.c_char_p,C.POINTER(C.c_int64),C.c_void_p]
    treefn.restype=C.c_int
    def tree_score(tree,F):
        # Same LightGBM C prediction operation, original model/iteration/thread settings.
        if F.shape!=(7,318) or F.dtype!=np.dtype('f4') or not F.flags.c_contiguous: raise ValueError('WU43 tree packet ABI')
        out=np.empty(7,'f8');n=C.c_int64()
        _safe_call(treefn(tree._handle,F.ctypes.data,0,7,318,1,0,0,tree.best_iteration,b'num_threads=1',C.byref(n),out.ctypes.data))
        if n.value!=7:raise RuntimeError('WU43 tree prediction size')
        return out
    def fast(m,x,mask,p):
        if np.size(x)!=140 or np.size(p)!=2 or np.size(mask)!=2 or m not in range(1,10):
            STATS['original_fallback']+=1
            return original(m,x,mask,p)
        mask=original_frozen_mask(mask) if frozen else np.asarray(mask,'i4')
        a={'x':np.asarray(x,'f4').reshape(1,140),'mask':mask.reshape(1,2)}
        p=np.asarray(p,'i1').reshape(2)
        B=[owner.r['basis'](a,s) for s in (0,1)]
        out=np.zeros((1,790),'f4');out[:,:140]=a['x'];out[:,140:379]=B[0];out[:,379:618]=B[1]
        if m!=1:
            packet=native(B)
            for mode in (0,1):
                H=owner.H[mode,m];J=owner.J[mode,m];rt=RATE[mode];row=out[0,618+86*mode:704+86*mode];c=row[:2];sc=row[2:58].reshape(4,7,2);pol=row[58:].reshape(2,7,2)
                for s in (0,1):
                    b=B[s];F=packet[s];d=b@H[f'corr{s}'];c[s]=(d[:,0]+3*d[:,1])[0]
                    ac=b@H[f'actual{s}'];vi=np.clip((b@H[f'virtual{s}'])[:,0],0,1);ap=b@J[f'actual{s}'];vp=np.clip((b@J[f'virtual{s}'])[:,0],0,1)
                    if p[mode]<0:
                        g=np.matmul(F,H[f'direct{s}']).reshape(7,4)
                        quality=g[:,0]+4*(g[:,1]-rt*g[:,2])-.15*g[:,3];sc[0,:,s]=quality
                        sc[1,:,s]=tree_score(owner.trees[mode,m,s],F[:,0,:])
                        sc[2,:,s]=quality+.30*(np.clip(ac[:,1],0,1)-rt)+.12*np.clip(ac[:,0],-2,8)+.25*(vi-.5)
                        sc[3,:,s]=g[:,0]+.3*(g[:,1]-rt*g[:,2])-.1*g[:,3]
                        STATS['tree_groups']+=1;STATS['tree_calls_avoided']+=6;STATS['frozen_economic_states']+=7
                    g=np.matmul(F,J[f'direct{s}']).reshape(7,4)
                    quality=g[:,0]+4*(g[:,1]-rt*g[:,2])-.15*g[:,3]
                    pol[0,:,s]=quality+.25*(np.clip(ap[:,1],0,1)-rt)+.10*np.clip(ap[:,0],-2,8)+.20*(vp-.5)
                    pol[1,:,s]=g[:,0]+.25*(g[:,1]-rt*g[:,2])-.15*g[:,3]
                    STATS['frozen_policy_states']+=7
        if not np.isfinite(out).all():raise RuntimeError('WU43 V16 nonfinite')
        STATS['singleton_calls']+=1
        return out
    if verify:
        def checked(*a,**kw):
            z=fast(*a,**kw);ref=original(*a,**kw)
            if z.dtype!=ref.dtype or z.shape!=ref.shape or z.tobytes()!=ref.tobytes():
                bad=np.flatnonzero(z.view('u4')!=ref.view('u4'));raise AssertionError(('WU43 V16 exact',bad[:12],z.ravel()[bad[:5]],ref.ravel()[bad[:5]]))
            STATS['exact_fields']+=z.size
            return z
        owner.static=checked
    else:owner.static=fast

def install(ns,verify=False):install_one(ns['v16'],verify)

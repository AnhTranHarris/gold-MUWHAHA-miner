"""Native C49–51 independent destructive adviser and reciprocal handoff.
No new mathematics, training, policy weights or economic authority.
The actual held-out July archive is intentionally NOT a full-offer runtime bank.
"""
from pathlib import Path
import ctypes as C
import hashlib,json
import numpy as np

P=C.c_void_p; I=C.c_int; L=C.c_int64

def digest(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def ptr(x):return P(x.ctypes.data)
def bind(lib,name,args,ret=I):
    fn=getattr(lib,name);fn.argtypes=args;fn.restype=ret;return fn

def enable_peers(lib,handle):
    if bind(lib,'hg3_entry_peer_enable',[P])(handle)!=1:
        raise RuntimeError('native entry peer initialization rejected')

class LossHandoff:
    """Full original offer universe; prior-only independent loss adviser bank.
    Source manifest must identify the real quote tape and independent model.
    Unavailable offers are masked, never backfilled or copied from Profit.
    No future outcomes may be used to construct availability.
    """
    def __init__(self,path,offers,q,*,mode,quote_sha256,profit_bank=None,mode5_calibration=None):
        if not 0<=mode<=16:raise ValueError('original specialist mode 0–16')
        path=Path(path);manifest=json.loads(path.with_suffix('.json').read_text())
        if (manifest.get('data_sha256')!=digest(path) or manifest.get('quote_sha256')!=quote_sha256
            or manifest.get('objective')!='maximum-loss-severity' or manifest.get('population')!='complete-original-offer-universe'
            or manifest.get('availability')!='prior-only-no-outcome-selection' or manifest.get('independent_loss_bank') is not True):
            raise ValueError('unverified independent destructive bank or source population')
        model=manifest.get('loss_model_sha256','')
        if len(model)!=64 or any(c not in '0123456789abcdef' for c in model):raise ValueError('missing independent model identity')
        if profit_bank is not None:
            pr=json.loads(Path(profit_bank).with_suffix('.json').read_text())
            if model in (pr.get('native_heads_sha256'),pr.get('v12_heads_sha256'),pr.get('data_sha256')):raise ValueError('profit model cannot be relabeled as loss')
        if mode==5 and mode5_calibration is None and manifest.get('loss_legacy_calibrated') is not True:raise ValueError('mode 5 requires genuine independently prior-calibrated loss switches')
        offers=np.asarray(offers,dtype='i4');n=len(offers)
        with np.load(path,allow_pickle=False) as z:
            if len(z['f'])<n or np.any(np.diff(z['f'])<=0) or not np.array_equal(z['f'][:n],offers):raise ValueError('full-offer identity mismatch')
            if np.any(offers<=0) or np.any(offers>=len(q)) or not np.array_equal(z['decision_ms'][:n],q['t'][offers-1]):raise ValueError('decision quote mismatch')
            fields=(('advice','f4',(n,7,9)),('original_state','i1',(n,)),('group','i1',(n,)),('legacy','i1',(n,2)),('available','u1',(n,)),('trained_before_ms','i8',(n,)))
            arrays=[]
            for name,dt,shape in fields:
                a=z[name][:n]
                if a.shape!=shape or a.dtype!=np.dtype(dt):raise ValueError(f'invalid {name} width or dtype')
                arrays.append(np.ascontiguousarray(a))
        a,st,g,l,v,fit=arrays;ok=v==1
        if np.any(v>1) or np.any(fit[ok]<0) or np.any(fit[ok]>=q['t'][offers[ok]-1]) or not np.isfinite(a[ok,:,:5]).all() or np.isinf(a[ok]).any() or not np.isin(st[ok],np.arange(-1,7)).all() or not np.isin(g[ok],np.arange(-1,4)).all() or not np.isin(l[ok],[0,1]).all():raise ValueError('invalid or noncausal bank inputs')
        if mode==5 and mode5_calibration is not None:
            from .mode5 import load_table,apply_table
            table,cutoff,receipt=load_table(mode5_calibration,manifest['loss_r61_model_sha256'])
            l,v,fit=apply_table(a,g,v,fit,q['t'][offers-1],table,cutoff)
            arrays[3:]=[np.ascontiguousarray(z) for z in (l,v,fit)];ok=v==1
            manifest=dict(manifest,loss_legacy_calibrated=True,mode5_calibration_sha256=receipt['data_sha256'],mode5_calibration_cutoff_ms=cutoff)
        self.arrays=tuple(arrays);self.mode=mode;self.n=n;self.manifest=manifest;self.available_count=int(ok.sum())
    def bind(self,lib,handle):
        if bind(lib,'ml_specialist_init_masked',[P,I]+[P]*6)(handle,self.mode,*map(ptr,self.arrays))!=1:
            raise RuntimeError('native loss specialist binding rejected')

def read_entry(lib,handle,k,recipient,side,source,cutoff):
    """Book-addressed actual native evidence. None means absent, not zero."""
    m=np.empty(7,'i8');a=np.empty(9,'f4');t=np.empty(12,'f8')
    f=bind(lib,'hg3_entry_read',[P,I,I,I,I,L,P,P,P]);r=f(handle,k,recipient,side,source,cutoff,ptr(m),ptr(a),ptr(t))
    return (m,a,t) if r==1 else None

def collect(lib,handle,offers):
    """Collect all four original native evaluations in their independent domains.
    The two directional addresses share the exact signed contrast, not two votes.
    """
    n=len(offers);meta=np.full((n,4,7),-1,'i8');advice=np.full((n,4,9),np.nan,'f4');trace=np.full((n,4,12),np.nan,'f8');available=np.zeros((n,4),'u1')
    for k,d in enumerate(np.asarray(offers)-1):
        for lane,(r,o) in enumerate(((1,0),(2,1),(2,0),(1,1))):
            x=read_entry(lib,handle,k,r,0,o,int(d))
            if x is not None:meta[k,lane],advice[k,lane],trace[k,lane]=x;available[k,lane]=1
    return dict(meta=meta,advice=advice,trace=trace,available=available)

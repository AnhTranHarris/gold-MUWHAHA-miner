"""Optional streamed input/output fingerprints; no archive or trading decisions."""
import hashlib,importlib,struct,functools,time
from collections import Counter
import numpy as np
H={}
N=Counter()
T=Counter()
def feed(h,v):
    if isinstance(v,np.ndarray):
        h.update(b'A'+str(v.dtype).encode()+b':'+repr(v.shape).encode()+b':')
        h.update(np.ascontiguousarray(v).tobytes())
    elif isinstance(v,np.generic):feed(h,np.asarray(v))
    elif isinstance(v,(list,tuple)):
        h.update(b'L'+struct.pack('<Q',len(v)))
        for x in v:feed(h,x)
    elif isinstance(v,dict):
        h.update(b'D'+struct.pack('<Q',len(v)))
        for k,x in v.items():feed(h,k);feed(h,x)
    elif v is None:h.update(b'N')
    elif isinstance(v,(int,bool)):h.update(b'I'+struct.pack('<q',v))
    elif isinstance(v,float):h.update(b'F'+struct.pack('<d',v))
    elif isinstance(v,str):h.update(b'S'+struct.pack('<Q',len(v.encode()))+v.encode())
    else:raise TypeError(type(v))
def wrap(owner,name,key):
    original=getattr(owner,name)
    @functools.wraps(original)
    def trace(*a,**kw):
        h=H.setdefault(key,hashlib.sha256());N[key]+=1
        feed(h,a);feed(h,kw)
        t=time.perf_counter();v=original(*a,**kw);T[key]+=time.perf_counter()-t
        feed(h,v)
        return v
    setattr(owner,name,trace)
def install(ns):
    for v in range(12,22):
        owner=ns[f'v{v}']
        for method in ('static','policy','teach','received','stage'):
            if hasattr(owner,method):wrap(owner,method,f'v{v}.{method}')
    # V20's actually bound owner is R132Runtime, constructed later.
    from r132_native_connection import R132Runtime
    init=R132Runtime.__init__
    def traced_init(self,*a,**kw):
        init(self,*a,**kw)
        wrap(self.ref,'stage','v20.bound_stage')
    R132Runtime.__init__=traced_init
    from runtime_learning import BANK
    wrap(BANK,'predict','learning.predict')
    wrap(BANK,'update','learning.update')
def receipt():
    from runtime_learning import BANK
    h=hashlib.sha256()
    for key,obj in sorted(BANK.heads.items(),key=lambda x:repr(x[0])):
        feed(h,key);feed(h,obj.P);feed(h,obj.W);feed(h,obj.n);feed(h,obj.last)
    H['learning.final_coefficients']=h;N['learning.final_coefficients']=len(BANK.heads)
    return {k:{'calls':N[k],'sha256':h.hexdigest(),'callback_seconds':T[k]} for k,h in H.items()}

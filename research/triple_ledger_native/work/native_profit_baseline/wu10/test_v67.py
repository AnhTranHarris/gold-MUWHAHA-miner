import ctypes as C, os, time
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent;W=D.parents[1]/'runtime/triple_ledger_cumulative'
# Received native fixture geometry; this is a computational equivalence test,
# not a training population or market performance grade.
raw=np.load(W/'v9_fixture_capture.npz')['r'];z=np.load(W/'v7_parent_trace.npz')
assert np.array_equal(raw['f'],z['f']);n=len(raw)
r=raw.copy();f=np.ascontiguousarray(z['v6'][:,389:443],'f4')
h=np.ascontiguousarray(z['v7'][:,278:292],'f4');g=np.ascontiguousarray(z['v7'][:,292:306],'f4')
outdtype=np.dtype([('side','i4'),('score','f4'),('actual','f4'),('virt','f4')])
def out(a):
    o=np.empty(len(a),outdtype);o['side']=a[:,0];o['score']=a[:,1];o['actual']=a[:,2];o['virt']=a[:,3];return o
p=out(z['final6'][:,40:44]);b=out(z['final6'][:,32:36])
P=C.c_void_p;I=C.c_int;ptr=lambda x:x.ctypes.data
def bind(path,name,args):
    lib=C.CDLL(str(path));fn=getattr(lib,name);fn.argtypes=[P]*args+[I,P];fn.restype=I;return fn
fn=[]
for ver,name,args,v in [(6,'aovl6_policy_source_replay_received',2,[f]),(6,'aovl6_policy_received',2,[f]),(7,'aovl7_policy_received',5,[h,g,p,b])]:
    fn.append((ver,bind(W/f'v{ver}_policy.so',name,args),bind(D/'overrides'/f'v{ver}_policy.so',name,args),v))
# Original row chronology; allow the actual recorded label only at 32s,
# plus deliberate later releases for a subset to force invalidation.
delay=np.arange(n)%13*3000;release=raw['t']+32000+delay
for ver,old,new,args in fn:
    ta=tb=0.
    for i in range(n):
        r['valid']=np.where(release<=raw['dt'][i],raw['valid'],0)
        # The current quote is speculative until the next received callback.
        t0=r['t'][i];r['t'][i]=r['dt'][i]
        a=np.empty(64 if ver==6 else 96,'f4');b1=a.copy();v=[ptr(r),*map(ptr,args),i+1]
        t=time.perf_counter();assert old(*v,ptr(a));ta+=time.perf_counter()-t
        t=time.perf_counter();assert new(*v,ptr(b1));tb+=time.perf_counter()-t
        np.testing.assert_array_equal(a,b1,err_msg=f'{ver} prefix {i}')
        r['t'][i]=t0
    print('V'+str(ver),'exact prefixes',n,'original sec',round(ta,3),'incremental sec',round(tb,3),'speedup',round(ta/tb,2),flush=True)

"""Exact original frozen domain, signed-zero geometry and distinct heads.
Timing alternates complete frozen static calls; not whole trading throughput.
"""
import os,sys,json,time
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
D=Path(__file__).resolve().parent;L=D.parent;R=L.parent/'runtime/triple_ledger_cumulative'
sys.path[:0]=[str(R),str(L)]
import numpy as np
from v16_frozen_domain import FrozenV16Domain
from warm_lifecycle.v16_state_packet import install_one,exact,STATS
import native_dispatch.fast as nd
from native_dispatch import _deep
nd.native=_deep;nd.install_stack();_deep.configure_clip(nd.ORIGINAL_CLIP);np.clip=_deep.clip
v=FrozenV16Domain();old=v.static;install_one(v,True);verified=v.static
rng=np.random.default_rng(1816);events=[]
masks=np.array([[256,0],[0,256],[128,511],[511,256],[255,128],[1,2]],'i4')
for m in range(1,10):
    for n in (1,2,3,8,16,64,65):
        for case in range(9 if n==1 else 3):
            x=rng.normal(size=(n,140)).astype('f4')
            if case%3==0:x.flat[::7]=-0.;x.flat[1::11]=np.nextafter(np.float32(0),np.float32(-1))
            if case%3==1:x.flat[::11]=np.float32(9)
            mask=np.resize(masks[(case+m)%6],(n,2)).astype('i4')
            p=np.full((n,2),-1,'i1') if case%3==0 else np.full((n,2),0 if case%3==1 else 1,'i1')
            if n>1:p[1::2,case%2]=-1
            if n==1 and case>=3:p[0]=[(case//3)-2,case%3-1]
            events.append((m,x,mask,p));verified(*events[-1])
# invalid source union must still be rejected, including fallback path.
for n in (1,65):
    try:verified(8,np.zeros((n,140),'f4'),np.zeros((n,2),'i4'),np.zeros((n,2),'i1'))
    except ValueError:pass
    else:raise AssertionError('invalid source union bypassed')
first=verified(*events[0]);saved=first.tobytes();verified(*events[-1]);assert first.tobytes()==saved
diagnostic=dict(STATS);v.static=old;install_one(v,False);fast=v.static
# Representative singleton mix of all original frozen schedule modes and
# admission support patterns; every timed input was directly verified above.
bench=[e for e in events if e[1].shape[0]==1]*5
def run(fn):
    t=time.perf_counter()
    for e in bench:fn(*e)
    return time.perf_counter()-t
for fn in (old,fast):run(fn)
pairs=[]
for i in range(4):
    if i%2==0:a=run(old);b=run(fast)
    else:b=run(fast);a=run(old)
    pairs.append(dict(control_s=a,candidate_s=b,speedup=a/b,events=len(bench)))
print(json.dumps(dict(exact_events=len(events),diagnostic=diagnostic,pairs=pairs,median_speedup=float(np.median([a['speedup'] for a in pairs]))),indent=2))

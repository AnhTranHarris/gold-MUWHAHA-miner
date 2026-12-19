"""Paired source-byte validation and paired singleton inference timings."""
import os,sys,time,json
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'): os.environ[k]='1'
D=Path(__file__).resolve().parent; L=D.parent; R=L.parent/'runtime/triple_ledger_cumulative';sys.path[:0]=[str(R),str(L)]
import numpy as np
from v16_frozen_domain import FrozenV16Domain
from warm_lifecycle.v16_wu43 import install_one,STATS
import native_dispatch.fast as nd
from native_dispatch import _deep
nd.native=_deep;nd.install_stack();_deep.configure_clip(nd.ORIGINAL_CLIP);np.clip=_deep.clip
owner=FrozenV16Domain();original=owner.static;install_one(owner,True);verify=owner.static
rng=np.random.default_rng(4316);events=[]
for m in range(1,10):
 for i in range(81):
  x=rng.normal(0,3,(1,140)).astype('f4')
  if i%4==0:x.flat[::7]=-0.;x.flat[1::11]=np.nextafter(np.float32(0),np.float32(-1))
  if i%4==1:x.flat[::11]=np.float32(9)
  mask=rng.integers(0,512,(1,2),dtype='i4');mask[0,0]|=1
  if i%5==0:mask[:]=[256,0]
  p=np.array([[i%3-1,(i//3)%3-1]],'i1');a=(m,x,mask,p);events.append(a);verify(*a)
# Other row shapes retain precisely the original function, including invalid mask rejection.
for n in (2,8,65):
 x=rng.normal(size=(n,140)).astype('f4');mask=np.ones((n,2),'i4');p=np.full((n,2),-1,'i1');verify(4,x,mask,p)
try:verify(4,np.zeros((1,140),'f4'),np.zeros((1,2),'i4'),np.zeros((1,2),'i1'))
except ValueError:pass
else:raise AssertionError('invalid union bypassed')
verified=dict(STATS);owner.static=original;install_one(owner,False);fast=owner.static
bench=events*2
def run(fn):
 t=time.perf_counter()
 for a in bench:fn(*a)
 return time.perf_counter()-t
for fn in (original,fast):run(fn)
pairs=[]
for i in range(3):
 if i%2:a,b=run(original),run(fast)
 else:b,a=run(fast),run(original)
 pairs.append({'control_s':a,'candidate_s':b,'speedup':a/b})
print(json.dumps({'source_fixture':verified,'paired_timings':pairs,'median_speedup':float(np.median([p['speedup'] for p in pairs]))},indent=2))

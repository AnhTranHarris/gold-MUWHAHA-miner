"""Stateful exact comparison of original and native admission on randomized
quote clocks; no model calibration, no production override."""
import sys,pathlib,copy,types,json
import numpy as np
W=pathlib.Path('work/lifecycle_population/warm_lifecycle').resolve();sys.path[:0]=[str(W.parent),str(W/'native_overlay_wu40')]
from warm_lifecycle.wu51_entry_routes import install14,install15,STATS
from v14_source import OriginalV14
from v15_source import OriginalV15
from v9_source import load
rng=np.random.default_rng(5113)
def owner(cls):
 v=cls.__new__(cls);v.month=-1;v.byid={};n=8 if cls==OriginalV14 else 12;v.th={(i,m):rng.uniform(-.2,.8,(n,2)) for i in range(2) for m in range(1,10)}
 if cls==OriginalV15:
  v.fallback={(i,m):rng.random(n)<.15 for i in range(2) for m in range(1,10)}
  v.r=load(W/'native_overlay_wu40/original_v15/research.py',{'eligible'})
 return v
for cls,install in ((OriginalV14,install14),(OriginalV15,install15)):
 a=owner(cls);b=copy.copy(a);b.byid={};install(b);dt=1700000000000;next_parent=[dt,dt]
 for d in range(3000):
  m=2+d//1000;dt+=int(rng.integers(1,8000));t=dt+int(rng.choice([0,1,50,1999,2000,2001,4000]));p=np.full(2,-1,'i4')
  for i in range(2):
   if dt>=next_parent[i] and rng.random()<.5:p[i]=int(rng.integers(0,2));next_parent[i]=dt+31000
  pop=int(rng.integers(0,4));mask=int(rng.integers(0,4096));old=int(rng.integers(0,64));x=rng.normal(size=417 if cls==OriginalV14 else 887).astype('f8');args=(m,pop,mask,dt,t,d,d+1,x,p) if cls==OriginalV14 else (m,pop,mask,old,dt,t,d,d+1,x,p)
  x0=a.policy(*args);x1=b.policy(*args);assert np.array_equal(x0,x1),(cls,d,x0,x1)
  assert a.slots==b.slots and a.last==b.last,(cls,d,'reservation')
  keys=('parent_ends','full','full_dt') if cls==OriginalV14 else ('parent_slot','parent_last','offer_ids','offer_dt')
  assert all(getattr(a,k)==getattr(b,k) for k in keys),(cls,d,'parent')
  if cls==OriginalV15:assert a.byid[d]['snap']==b.byid[d]['snap']
print(json.dumps({'exact_events':6000,'exact_policy_outputs':120000,'exact_parent_and_route_states':True,'stats':dict(STATS)},indent=2))

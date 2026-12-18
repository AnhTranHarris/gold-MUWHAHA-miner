"""Exact singleton geometry, side identities, frozen fold heads, fallback."""
import os,sys
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
D=Path(__file__).resolve().parent;L=D.parent;R=L.parent/'runtime/triple_ledger_cumulative'
sys.path[:0]=[str(R),str(L)]
import numpy as np
from v13_source import OriginalV13
from v14_source import OriginalV14
from warm_lifecycle.formation_reuse import install13,install14,pair,STATS,exact
v=OriginalV13();w=OriginalV14()
install13(v,True);install14(w,True)
rng=np.random.default_rng(1314)
for mask in list(range(64))+[-2147483648,-1,2147483647,4095]:
 a=np.array([mask],'i4')
 assert pair(mask)==tuple(int(v.r['form'](a,s)[0]) for s in (0,1))
for m in range(1,10):
 for k in range(64):
  g=rng.normal(size=52).astype('f4');h=rng.normal(size=72).astype('f4')
  if k%4==0:
   g[:6]=[0.,-0.,-1e-44,1e-44,-.15,.15]
   h[:6]=[0.,-0.,-1e-44,1e-44,-.15,.15]
  pop=k%4
  v.static(m,pop,k,g)
  w.static(m,pop,k*63,h)
 print('fold',m,'passed',flush=True)
v.static(8,[0,2],[3,32],np.stack([g,g[::-1]]))
w.static(8,[0,2],[3,32],np.stack([h,h[::-1]]))
assert STATS['v13_static_verified']==STATS['v14_static_verified']==576
assert STATS['v13_static_fallback']==STATS['v14_static_fallback']==1
print(dict(STATS))

"""Independent singleton and non-singleton exact H06R4B prediction fixtures."""
import os,sys
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
W=Path(__file__).resolve().parent;L=W.parent
sys.path[:0]=[str(L.parent/'c42/c34/full/triple_ledger_cumulative'),str(L)]
from warm_lifecycle.state_reuse import install_hazard_prediction,STATS,exact
from h06r4b_source import D
import numpy as np
old,fast=install_hazard_prediction(True)
rng=np.random.default_rng(462)
for m in range(2,10):
 with np.load(D/f'models_{m}.npz') as mod:
  for mode,co in mod.items():
   for g in range(6):
    for k in range(32):
     x=rng.normal(0,1,(1,1,40)).astype('f4')
     if k%4==0:x[0,0,:4]=[0.,-0.,1.,-1.]
     d=(x,np.ones((1,1),'i4'),np.array([[g]],'i1'),None,None,None,None,None)
     fast(d,co,mode)
   # Multi-row and missing group go unchanged through the original source.
   for g in [np.array([[-1]],'i1'),np.array([[0,4]],'i1')]:
    d=(rng.normal(size=(*g.shape,40)).astype('f4'),np.ones(g.shape,'i4'),g,None,None,None,None,None)
    for a,b in zip(fast(d,co,mode),old(d,co,mode)):exact(a,b,'hazard fallback')
 print('fold',m,'passed',flush=True)
print(dict(STATS))
assert STATS['hazard_predictions_verified']==3072 and STATS['hazard_prediction_fallback']==32

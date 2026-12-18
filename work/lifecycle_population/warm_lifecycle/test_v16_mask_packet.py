import os,sys
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
D=Path(__file__).resolve().parent;L=D.parent;R=L.parent/'runtime/triple_ledger_cumulative';sys.path[:0]=[str(R),str(L)]
import numpy as np
from v16_frozen_domain import FrozenV16Domain
from warm_lifecycle.feature_packet_reuse import install_one,STATS
v=FrozenV16Domain();install_one(v,16,True);rng=np.random.default_rng(1693)
for m in range(1,10):
 for mask in ([256,0],[128,511],[511,256],[0,256],[255,128],[1,2]):
  v.static(m,rng.normal(size=140).astype('f4'),np.array(mask,'i4'),np.array([-1,-1],'i1'))
try:v.static(8,np.zeros(140,'f4'),np.array([0,0],'i4'),np.array([-1,-1],'i1'))
except ValueError:pass
else:raise AssertionError('invalid source union accepted')
print('54 inherited frozen mask cases and invalid union guard passed',dict(STATS))

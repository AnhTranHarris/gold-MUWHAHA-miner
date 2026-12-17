"""Compare every output field and state on all folds, sides, stages with authentic frozen models.
Synthetic boundary inputs exercise the kernels; no synthetic quote speed or trading claims."""
import os,sys,json
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent.parent/'runtime/triple_ledger_cumulative'))
from stage_exact import install_one,STATS
from v19_source import OriginalV19
from v20_source import OriginalV20
from v21_source import OriginalV21
import numpy as np
rng=np.random.default_rng(911)
owners=[OriginalV19(),OriginalV20(),OriginalV21()]
for z in owners:install_one(z,True)
f=lambda n:rng.normal(0,.5,n).astype('f4')
# Include absent parents, both directions, differing schedules, short/long delays and all folds.
for m in range(1,10):
 for i in range(72):
    p=np.array([(i//3)%3-1,i%3-1],'i4'); origin=i+10000*m;dt=1767225600000+i*3000
    for k in range(3):
        owners[0].stage(m,origin,origin+k,k,dt,dt+k*600,dt+k*600+10,i%4,1,p,f(72))
        owners[1].stage(m,origin,origin+k,k,dt,dt+k*600,dt+k*600+10,i%4,1,p,f(72),f(84),f(104))
    for k in range(2 if (p>=0).any() else 1):
        owners[2].stage(m,origin,k,(i*37+k)%972,1,i%4,p,p,f(60),f(84),f(96))
 print('fold',m,'PASS',flush=True)
print(json.dumps(dict(STATS),sort_keys=True))

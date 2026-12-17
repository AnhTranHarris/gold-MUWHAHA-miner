"""Independent all-fold packet and threshold-edge checks."""
import os,sys,json
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
D=Path(__file__).resolve().parent;sys.path[:0]=[str(D.parent.parent/'runtime/triple_ledger_cumulative'),str(D.parent/'speed3')]
from v17_source import OriginalV17
from v18_source import OriginalV18
from static_exact import install_v17 as parent_v17
from feature_exact import install_v17,install_v18,STATS
import numpy as np
v=OriginalV17();w=OriginalV18();parent_v17(v);install_v17(v,True);install_v18(w,True)
rng=np.random.default_rng(1029)
for m in range(1,10):
 for k in range(128):
    x=rng.normal(0,1,96).astype('f4');g=rng.normal(0,1,72).astype('f4');top=rng.normal(0,1,84).astype('f4');h=rng.normal(0,1,84).astype('f4')
    if k%4==0:
        x[0]=np.float32(.12);x[1]=0;x[2]=np.float32(-.05);h[33]=np.float32(.25 if k%8==0 else .5)
    if k%16==0:x[2]=-0.
    v.static(m,g,top,h,[k%4]);w.keys(x[None],h[None],np.array([1767225600000+k*14400000],'i8'),np.array([k%4],'i4'))
 print('month',m,'PASS',flush=True)
print(json.dumps(STATS))

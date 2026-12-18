"""Paired isolated V17 full-static timing, separate from protected replay."""
import os,sys,time,json
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
os.environ.pop('TL_V17_SCORE_VERIFY',None)
D=Path(__file__).resolve().parent;L=D.parent;R=L.parent/'runtime/triple_ledger_cumulative'
sys.path[:0]=[str(R),str(L/'speed3'),str(L/'speed10'),str(L)]
import numpy as np
from v17_source import OriginalV17
from static_exact import install_v17 as parent
from feature_exact import install_v17 as geometry
from warm_lifecycle.state_reuse import install_v17,exact
def owner(fast):
    os.environ['TL_V17_SCORE_REUSE']=str(int(fast))
    a=OriginalV17();parent(a);geometry(a);install_v17(a,False)
    return a
a,b=owner(False),owner(True)
rng=np.random.default_rng(1737)
events=[(m,rng.normal(size=72).astype('f4'),rng.normal(size=84).astype('f4'),rng.normal(size=84).astype('f4'),[i%4]) for m in range(2,10) for i in range(96)]
for e in events:exact(a.static(*e),b.static(*e),'full V17 isolated benchmark parity')
def run(o):
    t=time.perf_counter()
    for e in events:o.static(*e)
    return time.perf_counter()-t
vals=[]
for k in range(4):
    if k%2==0:x,y=run(a),run(b)
    else:y,x=run(b),run(a)
    vals.append(dict(control_s=x,candidate_s=y,speedup_pct=(x/y-1)*100,events=len(events)))
print(json.dumps(dict(scope='full V17 static packet only; 8 active frozen folds; 768 independent events per arm; exact parity before time; alternating AB/BA order',runs=vals,median_speedup_pct=float(np.median([x['speedup_pct'] for x in vals]))),indent=2))

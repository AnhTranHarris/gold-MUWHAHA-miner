"""Full static callback AB/BA timing, not full trading-bot throughput."""
import os,sys,time,json
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
os.environ.pop('TL_COOPERATIVE_SCORE_VERIFY',None);os.environ['TL_V17_SCORE_REUSE']='1'
D=Path(__file__).resolve().parent;L=D.parent;R=L.parent/'runtime/triple_ledger_cumulative'
sys.path[:0]=[str(R),str(L/'speed3'),str(L/'speed10'),str(L)]
import numpy as np
from v15_source import OriginalV15
from v17_source import OriginalV17
from coop_compute.fast import install_v15 as its15
from static_exact import install_v17 as parent17
from feature_exact import install_v17 as geometry17
from warm_lifecycle.state_reuse import install_v15 as cohort,install_v17 as states,exact
from warm_lifecycle.cooperative_score_reuse import install_regime
def own15(fast):
    os.environ['TL_COOPERATIVE_SCORE_REUSE']=str(int(fast));v=OriginalV15();its15(v);cohort(v,False);return v
def own17(fast):
    v=OriginalV17();parent17(v);geometry17(v);states(v,False)
    if fast:install_regime(v)
    return v
rng=np.random.default_rng(15088);a=[];b=[]
for m in range(2,10):
    for k in range(96):
        x=rng.normal(size=72).astype('f4');z=rng.normal(size=84).astype('f4');h=rng.normal(size=84).astype('f4')
        a.append((m,k%4,k%64,k%16,x,z));b.append((m,x,z,h,[k%4]))
def pair(x,y,e):
    for i in e:exact(x.static(*i),y.static(*i),'full frozen callback')
    def run(o):
        t=time.perf_counter()
        for i in e:o.static(*i)
        return time.perf_counter()-t
    res=[]
    for k in range(4):
        if k%2==0:p,q=run(x),run(y)
        else:q,p=run(y),run(x)
        res.append(dict(control_s=p,candidate_s=q,speedup_pct=100*(p/q-1),events=len(e)))
    return dict(runs=res,median_speedup_pct=float(np.median([x['speedup_pct'] for x in res])))
print(json.dumps(dict(scope='768 full static callbacks per arm; 8 active frozen folds; 4 alternating AB/BA pairs; exact prior parity',v15=pair(own15(False),own15(True),a),v17=pair(own17(False),own17(True),b)),indent=2))

"""Isolated same-input specialist timing; not whole-engine or market evidence."""
import os,sys,time,json
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
D=Path(__file__).resolve().parent;W=D.parent.parent/'runtime/triple_ledger_cumulative';sys.path[:0]=[str(D.parent),str(W)]
import numpy as np
from native_cooperative_packets import fast as F
from r5cde_source import OriginalR5CDE
from v6_source import OriginalV6
from v18_source import OriginalV18
from native_dispatch.fast import install as install_native_dispatch
from speed10.dispatch_frozen import install as install_dispatch
from speed3.static_exact import install_v18 as install_static
from coop_compute.fast import install_v18 as install_coop
from speed10.feature_exact import install_v18 as install_keys
install_dispatch();os.environ["TL_DISPATCH_STAGE"]="deep_stack";install_native_dispatch({})
rng=np.random.default_rng(20261218)
n=512;reps=3;r={}
def compare(name,fn0,fn1,rows,before=lambda:None):
    def run(fn):
        before();t=time.perf_counter()
        for row in rows:fn(*row)
        return time.perf_counter()-t
    a=[];b=[]
    for _ in range(reps):
        a.append(run(fn0));b.append(run(fn1));b.append(run(fn1));a.append(run(fn0))
    r[name]=dict(calls_per_run=len(rows),parent_s=a,candidate_s=b,pooled_gain_pct=100*(sum(a)/sum(b)-1),parent_calls_s=len(rows)*len(a)/sum(a),candidate_calls_s=len(rows)*len(b)/sum(b))
    print(name,r[name],flush=True)
a=OriginalR5CDE(W/'original_v3');before=a.calculate_extra;F.install_cde(a)
rows=[]
for i in range(n):
    x=rng.normal(size=(1,234)).astype('f4');x[0,34:38]=rng.uniform(0,5,4);x[0,225]=rng.uniform(0,80)
    p=rng.normal(size=(1,2)).astype('f4');b=rng.normal(size=(1,383)).astype('f4');rows.append((x,None,[1],p,b))
compare('R5CDE',before,a.calculate_extra,rows)
v=OriginalV6(W/'original_v6',W/'original_v4',W/'original_v5');before=v.calculate;F.install_v6(v)
rows=[]
for i in range(n):
    raw=rng.uniform(-1,1,(1,30));raw[0,29]=i%24
    rows.append((raw,rng.normal(size=(1,228)).astype('f4'),rng.normal(size=(1,210)).astype('f4'),rng.normal(size=(1,180)).astype('f4')))
compare('V6',before,v.calculate,rows)
v0=OriginalV18();v1=OriginalV18()
for v in (v0,v1):install_static(v);install_coop(v);install_keys(v)
F.install_v18(v1)
for m in (1,5):
    rows=[(m,i,1000000+i*5000,1000025+i*5000,i%4,np.array([i%3-1,i//3%3-1],'i4'),rng.normal(0,.7,1340),rng.normal(0,.8,96).astype('f4')) for i in range(n)]
    compare('V18_month'+str(m),v0.received,v1.received,rows,lambda:(v0.reset(),v1.reset()))
(D/'isolated_benchmark.json').write_text(json.dumps(dict(scope='Same finite synthetic inputs, repeated serial alternating dispatch, original source models and optimized V18 parent methods; no market evidence; no matured-teach work in timing',benchmarks=r),indent=2)+'\n')

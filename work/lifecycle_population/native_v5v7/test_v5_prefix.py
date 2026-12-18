"""Variable V5 prefixes, original model owners and independent adaptive states."""
import os,sys,json
from pathlib import Path
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[key]='1'
os.environ['TL_V5V7_PARITY']='1'
D=Path(__file__).resolve().parent;W=D.parent.parent/'runtime/triple_ledger_cumulative'
sys.path[:0]=[str(D.parent),str(W),str(D.parent/'speed6')]
import numpy as np
from native_v5v7 import fast as F
from v5_source import OriginalV5
from speed6.v5_prefix import install
rng=np.random.default_rng(20261218)
parent=OriginalV5(W/'original_v5',W/'original_v4');candidate=OriginalV5(W/'original_v5',W/'original_v4')
for o in (parent,candidate):
    o.authority_last=lambda X,raw,meta,y,v:None # replaced entirely by actual approved prefix adapter
p=install({'v5':parent});c=install({'v5':candidate});F.install_v5(candidate)
N=52;raw=rng.uniform(0,1,(N,30));raw[:,8:29]=rng.normal(0,1,(N,21));raw[:,29]=rng.integers(0,24,N)
meta=np.column_stack([np.arange(N)*5000,np.arange(N)*5000+25,np.arange(N)+1]).astype('i8')
y=rng.integers(-100,101,(N,2,5),dtype='i4');v=np.ones((N,2),bool)
for i,n in enumerate((1,2,3,5,12,27,27,35,20,42,43,52)):
    x=rng.normal(0,1,(1,342)).astype('f4')
    # Force an original-prefix mismatch in one test, and use variable-length
    # prefix current-row replacements. Labels are constructed only for math QC.
    if i==8:raw[3,10]+=1.
    vv=v[:n].copy();vv[-1]=False
    args=(x,raw[:n],meta[:n],y[:n],vv)
    expected=parent.authority_last(*args);got=candidate.authority_last(*args)
    F.check(got,expected,'V5 independent full-prefix output')
assert p.rebuilds==c.rebuilds and p.n==c.n and p.new_rows==c.new_rows
r=F.receipt();r.update(scope='Constructed variable prefixes, original model prediction shapes, independent online owners, prefix reset and current-row handling',prefix_rebuilds=c.rebuilds,candidate_rows=c.new_rows,fixture_cases=12)
(D/'fixture_v5_prefix.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r),flush=True)

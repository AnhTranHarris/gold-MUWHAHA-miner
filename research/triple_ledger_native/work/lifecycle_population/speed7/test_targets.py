"""Test actual pinned source transform on generated labels; native scan only."""
import ast,json,sys,time
from pathlib import Path
import numpy as np
from target_cache import TargetCache

src=Path(sys.argv[1])/'local_authority.py';g={'np':np}
node=next(n for n in ast.parse(src.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='targets')
node.decorator_list=[]
exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),str(src),'exec'),g)
original=g['targets'];c=TargetCache(original);r=np.random.default_rng(981)
N=100000
# Match native packed label ABI: 10 outcome ints + 2 validity ints per row.
labels=r.integers(-500,600,(N,12),dtype='i4');x=lambda n:labels[:n,:10].reshape(n,2,5)
checked=0;T=[]
for n in (1,2,250,256,257,510,513,600,300,301,900):
  labels[max(0,n-3):n,1]+=1
  q=c(x(n));np.testing.assert_array_equal(q,original(x(n)));checked+=q.size
# Force >256 disjoint changed intervals; must recompute all, not silently drop.
labels[:900:2,5]-=21
np.testing.assert_array_equal(c(x(900)),original(x(900)));checked+=900*4
for n in (1000,10000,50000,100000):
  q=c(x(n));np.testing.assert_array_equal(q,original(x(n)));checked+=q.size
  t0=t1=0.
  start_rows=c.stats['computed_rows']
  for k in range(100):
    # Outcome maturity edits near the chronological frontier, occasional
    # late changes to earlier rows, and a one-row static inference.
    i=n-1-k%19;j=int(r.integers(0,n)) if k%13==0 else i
    labels[i,1]+=1;labels[j,7]-=3;c(x(1))
    a=x(n);st=time.perf_counter();ref=original(a);t0+=time.perf_counter()-st
    st=time.perf_counter();got=c(a);t1+=time.perf_counter()-st
    np.testing.assert_array_equal(got,ref);checked+=got.size
  T.append(dict(rows=n,queries=100,original_seconds=t0,candidate_seconds=t1,speedup=t0/t1,transformed_rows=c.stats['computed_rows']-start_rows,prior_transformed_rows=n*100))
print(json.dumps(dict(source='original V5 local_authority.py targets; native scan + original NumPy transform',identical_values=checked,stats=dict(c.stats),benchmarks=T),indent=2))

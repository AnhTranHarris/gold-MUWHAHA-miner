"""Small isolated paired component benchmark, same captured inputs and pinned models."""
import os,sys,time,json,statistics
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
os.environ.pop('TL_COOP_PARITY',None)
D=Path(__file__).resolve().parent;W=D.parent.parent/'runtime/triple_ledger_cumulative'
sys.path[:0]=[str(D.parent),str(W)]
import numpy as np
from coop_compute import fast as F
from v15_source import OriginalV15
from v16_stream_exact import StreamingV16
from v18_source import OriginalV18
from v19_source import OriginalV19
from v20_source import OriginalV20
out={}
def bench(name,a,b,n):
 a();b();ta=[];tb=[]
 for i in range(3):
  for f,ls in ((a,ta),(b,tb)) if i%2==0 else ((b,tb),(a,ta)):
   t=time.perf_counter()
   for _ in range(n):f()
   ls.append((time.perf_counter()-t)/n)
 aa,bb=statistics.median(ta),statistics.median(tb)
 out[name]={'parent_us':aa*1e6,'candidate_us':bb*1e6,'speedup':aa/bb,'repetitions':n*3}
 print(name,out[name],flush=True)
f15=np.load(W/'v15_fixture_capture.npz');r=f15['a'][100];x=f15['geo'][100];z=f15['top'][100];a=OriginalV15();b=OriginalV15();F.install_v15(b)
for m in (1,9):
 args=(m,r['pop'],r['mask'],r['pad'],x,z);bench(f'v15_static_bundle{m}',lambda:a.static(*args),lambda:b.static(*args),1000)
del a,b
f16=np.load(W/'v16_fixture_capture.npz');a=StreamingV16();b=StreamingV16();F.install_v16(b)
m=9;S=a.static(m,f16['x'],f16['mask'],f16['p']);n=len(S)
def stream(o):
 o.reset(m)
 for j in range(n):o.policy(m,int(f16['f'][j])-1,int(f16['dt'][j]),int(f16['t'][j]),f16['mask'][j],f16['p'][j],S[j])
bench('v16_policy_224_offers_bundle9',lambda:stream(a),lambda:stream(b),10)
del a,b
f18=np.load(W/'v18_fixture_capture.npz');r=f18['rows'][100:101];x=f18['morph'][100:101];z=np.column_stack([f18[k][100:101] for k in ('geo','top','reg')]);a=OriginalV18();b=OriginalV18();F.install_v18(b)
def run(o,m):return o.frozen(m,o.features(x,z,r['dt'],r['pop']))
for m in (1,9):bench(f'v18_features_and_frozen_bundle{m}',lambda:run(a,m),lambda:run(b,m),1000)
del a,b
f19=np.load(W/'v19_fixture_capture.npz');a=OriginalV19();b=OriginalV19();F.install_v19(b);x=f19['stage'][1,100]['x'];z=f19['stage'][0,100]['x']
for m in (1,9):
 args=(m,1,1767225600000,3,x,z);bench(f'v19_geometry_bundle{m}',lambda:a.geometry(*args),lambda:b.geometry(*args),1000)
del a,b
f20=np.load(W/'v20_fixture_capture.npz');a=OriginalV20();b=OriginalV20();F.install_v20(b);x=np.concatenate((f20['stage'][0,100]['x'],f20['reg'][100]));z=np.concatenate((f20['passage'][100],f20['reg'][100]))
def run(o,m):return o.main(m,0,x),o.passage(m,z,True)
for m in (1,9):bench(f'v20_active_heads_bundle{m}',lambda:run(a,m),lambda:run(b,m),1000)
(D/'component_benchmark.json').write_text(json.dumps(out,indent=2)+'\n')

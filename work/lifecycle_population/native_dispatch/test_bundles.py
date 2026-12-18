"""Later-bundle source tests: captured features, every frozen bundle, not monthly replay."""
import os,sys,json
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
os.environ['TL_HOTPATH_PARITY']='1'
D=Path(__file__).resolve().parent;W=D.parent.parent/'runtime/triple_ledger_cumulative'
sys.path[:0]=[str(D.parent),str(W),str(D.parent/'speed9')]
import numpy as np
from native_hotpath import fast as F
from native_dispatch import _deep as native
native.configure_stack(np.column_stack,True);native.configure_clip(np.clip);np.column_stack=native.column_stack;np.clip=native.clip
from coop_compute import fast as C
from v14_source import OriginalV14
from v15_source import OriginalV15
from v19_source import OriginalV19
from v20_source import OriginalV20
from stage_exact import install_one
a=OriginalV14();F.install_v14(a);F.cache_target_labels(a,14)
b=OriginalV15();F.cache_target_labels(b,15)
v19=OriginalV19();r19=OriginalV19();v20=OriginalV20();r20=OriginalV20()
for z in (v19,r19,v20,r20):install_one(z,False)
for z in (v19,r19):C.install_v19(z)
for z in (v20,r20):C.install_v20(z)
F.install_stage(v19);F.install_stage(v20)
f14,f15,f19,f20=[np.load(W/f'v{k}_fixture_capture.npz') for k in (14,15,19,20)]
rr=f14['a'];x=f14['geo'];r15=f15['a'];r19st=f19['stage'];r20st=f20['stage']
rng=np.random.default_rng(1419)
for m in range(1,10):
 for i,j in enumerate(np.linspace(0,len(rr)-1,24,dtype=int)):
  row=rr[j];a.static(m,row['pop'],row['mask'],x[j]);y=np.r_[row['valid'],row['y']].astype('i4');p=rng.integers(-1,2,16,dtype='i4');a.targets(row['pop'],row['mask'],y,p)
  row=r15[j];y=np.r_[row['valid'],row['y']].astype('i4');p=rng.integers(-1,2,30,dtype='i4');b.targets(row['pop'],row['mask'],row['pad'],y,p)
  origin=m*100000+i*3;dt=1767225600000+i*3000;p=np.array([(i//3)%3-1,i%3-1],'i4')
  for k in range(3):
   args=(m,origin,origin+k,k,dt,dt+k*600,dt+k*600+10,i%4,1,p,r19st[k,j]['x'])
   C.eq(v19.stage(*args),r19.stage(*args))
   args2=(*args[:-1],r20st[k,j]['x'],f20['reg'][j],f20['passage'][j])
   C.eq(v20.stage(*args2),r20.stage(*args2))
 print('PASS bundle',m,dict(F.STATS),flush=True)
(D/'bundle_fixture.json').write_text(json.dumps(dict(bundles=9,v14_static=216,v14_targets=216,v15_targets=216,v19_packets=648,v20_packets=648,stats=dict(F.STATS),native_dispatch=native.stats(),scope='frozen bundles; captured January features and varied parent/target identities; not account replay'),indent=2)+'\n')

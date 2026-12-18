"""Frozen model and chronological admission checks, not actual monthly trading."""
import os,sys,time,json
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
os.environ['TL_COOP_PARITY']='1'
D=Path(__file__).resolve().parent;W=D.parent.parent/'runtime/triple_ledger_cumulative'
sys.path[:0]=[str(D.parent),str(W),str(D.parent/'speed9')]
import numpy as np
from coop_compute import fast as F
from v15_source import OriginalV15
from v16_stream_exact import StreamingV16
from v18_source import OriginalV18
from v19_source import OriginalV19
from v20_source import OriginalV20
from stage_exact import install_one
v15=OriginalV15();F.install_v15(v15)
v16=StreamingV16();v16r=StreamingV16();F.install_v16(v16)
v18=OriginalV18();F.install_v18(v18)
v19=OriginalV19();v19r=OriginalV19();F.install_v19(v19);install_one(v19,False);install_one(v19r,False)
v20=OriginalV20();v20r=OriginalV20();F.install_v20(v20);install_one(v20,False);install_one(v20r,False)
f15,f16,f18,f19,f20=[np.load(W/f'v{k}_fixture_capture.npz') for k in (15,16,18,19,20)]
a=f15['a'];g=f15['geo'];z=f15['top'];n=len(f16['dt']);r=f18['rows'];X=f18['morph'];G=np.column_stack([f18['geo'],f18['top'],f18['reg']]);st=f19['metadata']
rng=np.random.default_rng(915)
for m in range(1,10):
 for j in np.linspace(0,len(a)-1,24,dtype=int):
  v15.static(m,a[j]['pop'],a[j]['mask'],a[j]['pad'],g[j],z[j])
  X0=v18.features(X[j:j+1],G[j:j+1],r['dt'][j:j+1],r['pop'][j:j+1]);v18.frozen(m,X0)
 # Test every chronological source offer and mature branch release separately.
 S=v16r.static(m,f16['x'],f16['mask'],f16['p'])
 for j in range(n):
  args=(m,int(f16['f'][j])-1,int(f16['dt'][j]),int(f16['t'][j]),f16['mask'][j],f16['p'][j],S[j]);F.eq(v16.policy(*args),v16r.policy(*args))
  for k in ('slots','fixed','pc'):F.eq(getattr(v16,k),getattr(v16r,k))
  for k in ('pre','branch'):F.eq(v16.rows[-1][k],v16r.rows[-1][k])
  v16.teach(m,args[1],0,f16['y'][j]);v16r.teach(m,args[1],0,f16['y'][j])
 for j in range(n):
  d=int(f16['f'][j])-1;F.eq(v16.teach(m,d,1,f16['y'][j]),v16r.teach(m,d,1,f16['y'][j]))
 # Same actual captured feature vectors, all stage/k, mixed independent parents.
 for i in range(24):
  origin=100000*m+i;dt=1767225600000+i*3000;p=np.array([(i//3)%3-1,i%3-1],'i4');j=int(i*(len(a)-1)/23)
  for k in range(3):
   xx=f19['stage'][k,j]['x'];args=(m,origin,origin+k,k,dt,dt+k*600,dt+k*600+10,i%4,1,p,xx)
   F.eq(v19.stage(*args),v19r.stage(*args))
   args2=(*args[:-1],f20['stage'][k,j]['x'],f20['reg'][j],f20['passage'][j])
   F.eq(v20.stage(*args2),v20r.stage(*args2))
 print('PASS bundle',m,'counts',dict(F.STATS),flush=True)
(D/'fixtures.json').write_text(json.dumps({'bundles':9,'v16_offers':9*n,'v16_mature_branches':9*n,'v19_stage_packets':648,'v20_stage_packets':648,'stats':dict(F.STATS),'scope':'captured features, frozen models, synthetic stage parent combinations; not later-month replay'},indent=2)+'\n')

"""All nine original monthly frozen bundles; captured source packets, not monthly account replay."""
import os,sys,json,itertools
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
D=Path(__file__).resolve().parent; W=D.parent.parent/'runtime/triple_ledger_cumulative'
sys.path[:0]=[str(D.parent),str(W),str(D.parent/'speed9')]
import numpy as np
from v19_source import OriginalV19
from v20_source import OriginalV20
from native_packets import fast as F
a=OriginalV19();b=OriginalV20();F.install_one(a,True);F.install_one(b,True)
f19=np.load(W/'v19_fixture_capture.npz');f20=np.load(W/'v20_fixture_capture.npz')
r19=f19['stage'];r20=f20['stage'];total=0
# Nine distinct BUY/SELL/absent parent combinations; use full separate parents and all stages.
parents=list(itertools.product((-1,0,1),repeat=2))
for m in range(1,10):
 for i,j in enumerate(np.linspace(0,len(r19[0])-1,45,dtype=int)):
  origin=m*100000+i*10;dt=1767225600000+i*3001;parent=np.array(parents[i%9],'i4')
  for k in range(3):
   args=(m,origin,origin+k,k,dt,dt+k*500+(i%3)*100,dt+k*700+50,i%4,i%2,parent)
   aa=(*args,r19[k,j]['x']);bb=(*args,r20[k,j]['x'],f20['reg'][j],f20['passage'][j] if k==0 else np.full(104,np.nan,'f4'))
   if F.DIRECT:
    dest_a=(np.empty(854,'f8'),np.empty(48,'i4'),np.empty(48,'f4'))
    dest_b=(np.empty(696,'f8'),np.empty(40,'i4'),np.empty(40,'f4'))
    F.frame_into(a,aa,dest_a);F.frame_into(b,bb,dest_b)
    assert not hasattr(a,'_tl_packet_dest') and not hasattr(b,'_tl_packet_dest')
   else:a.stage(*aa);b.stage(*bb)
   total+=1
  assert not a.origin and not b.wait
 print('PASS bundle',m,F.receipt(),flush=True)
result=dict(bundles=9,origins=405,stage_packets_per_specialist=total,all_parent_pairs=9,
            scope='captured January source features, every original frozen bundle, independent reference stage state; not account replay',
            checks=F.receipt())
(D/('direct_bundle_fixture.json' if F.DIRECT else 'bundle_fixture.json')).write_text(json.dumps(result,indent=2)+'\n')

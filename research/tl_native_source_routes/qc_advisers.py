import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
from bridge import Packet, ROOT, HERE
import numpy as np, json
from original_r99.route_inference import infer,original_functions
from v16_frozen_domain import original_frozen_mask
from v16_stream_exact import StreamingV16
p=Packet();p.register_reference(StreamingV16());a=np.load(ROOT/'v16_fixture_capture.npz');b=np.load(ROOT/'v12_fixture_capture.npz')
index={int(f):i for i,f in enumerate(np.r_[b['r']['f'],b['e']['f']])}
l99=dict(np.load(ROOT/'original_r99/frozen_loss_models/policy_heads_1_7.npz'));l61=dict(np.load(ROOT/'original_r99/frozen_loss_models/r61_loss_heads.npz'))
n=len(a['f']);avail=np.array([int(f) in index for f in a['f']]);dc=np.zeros((n,2,80),'f4');x=np.zeros((n,60),'f4');g=np.zeros(n,'i4')
for i,f in enumerate(a['f']):
 if avail[i]:j=index[int(f)];dc[i]=b['dc'][j];x[i]=b['features'][j];g[i]=b['group'][j]
genuine=int(avail.sum());avail[::5]=False
source16=dict(f=a['f'],x=a['x'],mask=original_frozen_mask(a['mask']),p=a['p'])
source12=dict(f=a['f'],x=x,dc=dc,g=g,available=avail)
worst=0;cells=0
for m in range(2,10):
 # Stress both eligibility outcomes. Historical date in this fixture is Jan;
 # later bundles/eligibility are synthetic contract tests, never trade training.
 eligible=np.arange(n)%2==0
 h99=dict(np.load(ROOT/f'original_v16/policy_heads_1_{m}.npz'));h61=dict(np.load(ROOT/f'original_v12/heads_1_{m}.npz'))
 val,mask=infer(source16,source12,h99,h61,l99,l61,eligible)
 v=[];z=[]
 for i in range(n):
  b99=p.r99(m,a['x'][i],a['mask'][i],a['p'][i])[140:618].reshape(2,239);b61=p.r61(m,g[i],dc[i],x[i])[220:542].reshape(2,161)
  q,r=p.adviser(m,g[i],bool(avail[i]),bool(eligible[i]),b99,b61);v.append(q[0]);z.append(r[0])
 v=np.array(v);z=np.array(z)
 np.testing.assert_array_equal(z,mask);np.testing.assert_allclose(v,val,rtol=3e-5,atol=3e-5)
 e=float(abs(v-val).max());worst=max(worst,e);cells+=int(mask.sum());print(m,e,flush=True)
info=dict(real_matched_source_rows=genuine,reference_source_rows=n,artificial_missing_r61_contract_rows=int((~avail).sum()),all_bundles_adviser_packets=n*8,channel_validity_exact=True,valid_channels=cells,max_abs_difference=worst,loss_eligibility_contract_stress=True)
(HERE/'adviser_qc.json').write_text(json.dumps(info,indent=2)+'\n');print(info)

import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np,json
from pathlib import Path
from v9_source import OriginalV9
W=Path(__file__).resolve().parent
v9=OriginalV9(W/'original_v9');z=np.load(W/'v9_fixture_capture.npz');r=z['r'];parent=z['parent'];X=z['X'];geo=z['geo'];path=z['path'];exact=np.testing.assert_array_equal
fixture=routechecks=mutation=0
for month in range(2,10):
 st=v9.static(month,X,geo);p=path.copy();out=v9.policy(month,r,parent,st,p)
 for mode in range(2):
  z=v9.r['transform'](X[:,211*mode:211*mode+187].astype('f4'),geo);raw=z@v9.W[mode,month];np.testing.assert_allclose(st[:,64+439*mode:64+439*(mode+1)],np.column_stack((z,raw)),rtol=1e-12,atol=1e-12);fixture+=raw.size+z.size
  b=parent[:,mode];s=np.where(b>=0,b,r['sel'] if mode==0 else r['base_side']).astype('i4');pred,prob=v9.r['predictions'](r,s,z,v9.W[mode,month],mode);th=v9.th[mode,month];exact(out[39*mode+7:39*mode+14],np.array([sd[-1] for sc,sd in pred]));np.testing.assert_allclose(out[39*mode:39*mode+7],[sc[-1] for sc,sd in pred]);rs=[]
  for k,(sc,sd) in enumerate(pred):rs.append(v9.r['calc'](r,sc,sd,th[k],prob,k if k in (3,5) else 0)[-1]);routechecks+=1
  score,pred35=v9.score35(r,s,raw.reshape(-1,2,10))
  for k in (0,1):rs.append(v9.a['allocate'](r['dt'].copy(),r['t'].copy(),score,s,th[7+k],r['group'].copy(),r['y'].copy(),r['valid'].copy(),p,pred35,k)[-1]);routechecks+=1
  exact(out[39*mode+30:39*mode+39],rs)
 print("V9 frozen month fixture",month,flush=True)
 cutoff=r['dt'][-1];future=r['t']+32000>cutoff;rrr=r.copy();rrr['y'][future]=99999;ppp=p.copy();ppp[future]=99999;exact(v9.policy(month,rrr,parent,st,ppp),out);mutation+=out.size
receipt=dict(prior_month_frozen_fixture_coordinates=fixture,prior_month_router_checks=routechecks,future_mutation_fixture_checks=mutation,scope='Jan received input fixtures with archived Feb–Sep coefficients and thresholds, not a later-month market replay',fit_called=False)
(W/'v9_month_fixture_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt)

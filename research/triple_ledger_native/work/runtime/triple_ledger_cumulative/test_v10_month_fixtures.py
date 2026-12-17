"""Exercise all frozen V10 variants under archived Feb–Sep models using bounded recorded inputs, no fit."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np,json
from pathlib import Path
from v10_source import OriginalV10,BD,TYPES,ET
W=Path(__file__).resolve().parent;v=OriginalV10(W/'original_v10');f=np.load(W/'v10_fixture_capture.npz');r=f['r'];parent=f['parent'];X=f['X'];V9=f['V9'];geo=f['geo'];path=f['path'];exact=np.testing.assert_array_equal
coords=routes=mutations=prefix=0
for m in range(2,10):
 st=v.static(m,r,parent,X,V9,geo);d,ct=v.r['neighbors'](r['dt'].copy(),r['y'].copy(),r['valid'].copy());exact(st[:,94:98],d);sp=[];expected=[]
 for mode in range(2):
  b=np.zeros(len(r),BD);b['side']=parent[:,2*mode];b['score']=parent[:,2*mode+1];base=np.where(b['side']>=0,b['side'],b['score']>0).astype('i1');z=v.basis(X[:,211*mode:211*mode+187].astype('f4'),geo[:,:60],V9[:,:64].astype('f4'),d);coef=v.W[mode,m];rank=v.R[mode,m];cov=v.C[m].predict(geo[:,60:94],num_threads=1).astype('f4');p=np.zeros(len(r),'f4');xx=np.column_stack([z[:,1:179],geo[:,60:94]]).astype('f4')
  for side in (0,1):
   k=base==side
   if k.any():p[k]=v.H[mode,m][side].predict(xx[k],num_threads=1)
  th=v.th[mode,m];ps=v.r['scores'](r,b,base,z,coef)+v.e['pack'](r,b,base,z,coef,rank,cov)+[v.c['scorepack'](r,b,base,z,coef,cov)];s0=v.c['flip'](base,p,th[14:16]);s1=v.c['flip'](base,p,th[16:18]);ref=np.column_stack([z,*[z@w for w in coef],np.tanh(z@rank),cov,p,*ps,np.broadcast_to(th,(len(r),19)),s0,s1]);np.testing.assert_allclose(st[:,98+563*mode:98+563*(mode+1)],ref,rtol=1e-6,atol=1e-7,equal_nan=True);coords+=ref.size;sp.append(np.column_stack([*ps,s0,s1]));outputs=[v.route(r,base,b['side'],ps[k],th[k],typ) for k,typ in enumerate(TYPES+ET)]+[np.where(b['side']>=0,s0,-1),np.where(b['side']>=0,s1,-1),v.route(r,s0,b['side'],ps[14],th[18],0)];expected.extend(outputs);routes+=len(outputs)*len(r)
 stp=np.column_stack(sp);expected=np.array(expected).T
 for k in sorted(set(np.linspace(0,len(r)-1,20,dtype=int))):
  rr=r[:k+1].copy();future=rr['t']+32000>rr['dt'][-1];rr['y'][future]=999999;rr['valid'][future]=0
  exact(v.policy(m,rr,parent[:k+1],stp[:k+1]),expected[k]);prefix+=34;rr['y'][future]=-999999;exact(v.policy(m,rr,parent[:k+1],stp[:k+1]),expected[k]);mutations+=34
 print('V10 frozen fixture',m,flush=True)
receipt=dict(status='V10_FROZEN_FIXTURE_PASS',static_coordinates=coords,archived_router_output_coordinates=routes,prefix_checks=prefix,future_mutation_checks=mutations,scope='January independent recorded input fixtures with Feb–Sep archived models, not a later-month market replay',fit_called=False);(W/'v10_month_fixture_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt)

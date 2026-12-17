"""Verify original archived trajectory inference and every router variant, no retraining."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np,json
from pathlib import Path
from v11_source import OriginalV11,BD
from v10_source import OriginalV10
W=Path(__file__).resolve().parent;v=OriginalV11(W/'original_v11');v10=OriginalV10(W/'original_v10');f=np.load(W/'v11_fixture_capture.npz');r=f['r'];p=f['parent'];geo=f['geo'];parent=np.column_stack((p[:,0:2],p[:,5:7]));old=np.load(W/'v10_fixture_capture.npz');X=old['X'];V9=old['V9'];g10=old['geo'];exact=np.testing.assert_array_equal
coords=routes=prefix=mutation=0
for m in range(2,10):
 V10=v10.static(m,r,parent,X,V9,g10);p=p.copy();s=[]
 for mode in (0,1):
  base=np.where(parent[:,2*mode]>=0,parent[:,2*mode],parent[:,2*mode+1]>0).astype('i1');sc=V10[:,98+563*mode+494:98+563*mode+496];nth=v10.th[mode,m][9];p[:,5*mode+4]=v.route(r,base,sc,nth)
 A=v.static(m,r,p,V10,geo);z=v.r['basis'](geo);tr=v.r['traj'](geo);cd=v.r['codes_for'](tr);np.testing.assert_allclose(A[:,:881],np.column_stack([geo,z,tr,cd]),rtol=1e-6,atol=1e-7);coords+=len(r)*881;expected=[];packs=[]
 for mode in (0,1):
  w=v.models[mode,m];a=A[:,881+160*mode:881+160*(mode+1)];b=np.zeros(len(r),BD)
  for j,k in enumerate(BD.names):b[k]=p[:,5*mode+j]
  base=np.where(b['side']>=0,b['side'],b['score']>0).astype('i1');par=p[:,5*mode+4];nn,aa,vv,nd=v.r['bundle'](*v.book.predict(z,(w['native'],w['actual'],w['perfect'])));an,ac,av,ad=v.r['bundle'](*v.analog.pred(tr,(w['analog_x'],w['analog_y'],w['analog_norm'],w['analog_temp'])));gg=v.grammar.pred(geo[:,320:],w['grammar_w'],w['grammar_prior']);gd=(.60*(gg[:,1]-gg[:,0])+.30*(gg[:,3]-gg[:,2])+.10*(2*gg[:,4]-1)).astype('f4');ds=np.column_stack([nd,gd,ad]);mz=v.r['metafeat'](r,b,base,ds,nn,aa,vv,an,ac,av,gg);md=v.meta.predict(mz,base,w['meta'] if w['meta'].size else None);cons=(.45*nd+.15*gd+.40*ad).astype('f4');q=.65*nn+.35*an;sc=V10[:,98+563*mode+494:98+563*mode+496].astype('f4');cov=V10[:,98+563*mode+420].astype('f4');val=.48*np.clip(q[:,:2],0,1)+.32*np.clip(q[:,4:6],0,1)+.20*(.5+.5*np.tanh(q[:,2:4]));newsc=(.92*sc+.08*val*(.8+.2*cov[:,None])).astype('f4');win=np.clip(q[:,:2],0,1);cash=q[:,2:4];th=v.th[mode,m];scores=[v.r['switch_score'](nd,base),v.r['switch_score'](gd,base),v.r['switch_score'](ad,base),md,v.r['switch_score'](cons,base)];dirs=[v.r['flip'](base,x,th[2*k:2*k+2]) for k,x in enumerate(scores)];ref=np.column_stack([nn,aa,vv,nd,an,ac,av,ad,gg,gd,ds,mz,md,cons,q,*scores,*dirs,np.broadcast_to(th,(len(r),16)),*dirs,newsc,win,cash,cons]);np.testing.assert_allclose(a,ref,rtol=1e-6,atol=1e-7,equal_nan=True);coords+=ref.size;packs.append(np.column_stack([*dirs,newsc,win,cash,cons,cd]));o=[np.where(par>=0,d,-1) for d in dirs]+[v.route(r,dirs[3],newsc,th[10+k]) for k in (0,1)]+[v.adaptive(r,base,par,newsc,win,cash,cons,cd,th[12+k],th[14+k],int(k==0)) for k in (0,1)];expected.extend(o);routes+=len(r)*9
 expected=np.array(expected).T;sp=np.column_stack(packs)
 for k in sorted(set(np.linspace(0,len(r)-1,20,dtype=int))):
  rr=r[:k+1].copy();future=rr['t']+32000>rr['dt'][-1];rr['y'][future]=999999;rr['valid'][future]=0;exact(v.policy(m,rr,p[:k+1],sp[:k+1]),expected[k]);prefix+=18;rr['y'][future]=-999999;exact(v.policy(m,rr,p[:k+1],sp[:k+1]),expected[k]);mutation+=18
 print('V11 trajectory frozen fixture',m,flush=True)
receipt=dict(static_coordinates=coords,router_coordinates=routes,prefix_checks=prefix,future_mutation_checks=mutation,scope='Jan input fixture under archived Feb–Sep frozen models, not actual later-month replay',fit_called=False);(W/'v11_month_fixture_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt)

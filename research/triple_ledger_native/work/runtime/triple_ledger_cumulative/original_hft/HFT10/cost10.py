"""Out-of-time action loss/gain calibration, separate probability and conditional magnitude."""
import refine10 as H,run10 as J
from run10 import D,P,R,V,U,A7,A,TARGET,LAT,np,pd,sys,json
from sklearn.linear_model import Ridge,LogisticRegression
from sklearn.preprocessing import StandardScaler
import joblib
DESC=np.column_stack([TARGET/1000,np.array([0,.5,2,5,10]+[30]*8)/30,np.array([0]*5+[0,1]*4),np.eye(A)]).astype('f4')

def descriptors(z,p,ac,d):
 n=len(p);i=np.repeat(np.arange(n),A);a=np.tile(np.arange(A),n);x=z['x'];v=np.column_stack([x[i,0],x[i,1]/15,x[i,5],x[i,8],x[i,26],x[i,31],x[i,41],x[i,56],x[i,84],x[i,85],p[i,0],p[i,9],p[i,10],p[i,1]/15,ac[i,a,0]-ac[i,0,0],np.maximum(0,-ac[i,a,4]),d['loss'][i,a],d['gain'][i,a],d['bad'][i,a],d['pg'][i,a],d['tail'][i,a],d['support'][i]/40,DESC[a]]);return np.nan_to_num(v,nan=0,posinf=10,neginf=-10).clip(-30,30).astype('f4').reshape(n,A,v.shape[1])

def inputs(m):
 q=R.raw(m);pre=A7.prefix(q);book=H.priorbank(m,True);teacher=J.load(D/f'teacher_{m-1}.npz');mod=np.load(P.D/f'model_{m}.npz');rows=[]
 for pref in ['actual','transfer_actual','new_actual']:
  path=D/f'{pref}_{m}.npz'
  if not path.exists():continue
  v=J.load(path);z=P.scan(q,pre,v['f'],v['s'],v['j']);X=J.geom(q,z);p,ac,t=P.predict(z,mod['tc'],mod['co1'],mod['ac1'],mod['t1'],1)
  # Domain-specific neighbor weights per schedule, matching only preceding months.
  for ci in np.unique(v['ci']):
   u=v['ci']==ci;zz=J.take(z,u);dd=H.distribution(zz,X[u],book,teacher,p[u],ac[u],int(ci));f=descriptors(zz,p[u],ac[u],dd);k=zz['ak'].all(2)&zz['ak'][:,0].all(1)[:,None];k[:,0]=False;delta=(zz['av']-zz['av'][:,0:1]).min(2)/100.;rows.append(dict(X=f[k],y=delta[k],side=np.broadcast_to(zz['s'][:,None],k.shape)[k],ci=np.full(k.sum(),ci,'i1')))
 if rows:np.savez_compressed(D/f'cost_input_{m}.npz',**J.cat(rows))
 print('COST INPUT',m,sum(len(a['y']) for a in rows),flush=True)

def fit(m):
 rows=[J.load(D/f'cost_input_{k}.npz') for k in range(2,m) if (D/f'cost_input_{k}.npz').exists()];out={};
 if not rows:return out
 a=J.cat(rows)
 for ci in range(4):
  for side in [0,1]:
   u=a['side']==side;X=a['X'][u];y=a['y'][u];w=np.where(a['ci'][u]==ci,1.,.35);sc=StandardScaler().fit(X,sample_weight=w);X=sc.transform(X);heads=[]
   for sign in [-1,1]:
    v=np.maximum(sign*y,0);hit=v>0;prob=LogisticRegression(C=.1,max_iter=500).fit(X,hit,sample_weight=w) if hit.any() and (~hit).any() else float(np.average(hit,weights=w));reg=Ridge(alpha=25).fit(X[hit],v[hit],sample_weight=w[hit]) if hit.any() else 0.;heads.append((prob,reg))
   out[ci,side]=(sc,heads)
 joblib.dump(out,D/f'cost_model_{m}.joblib',compress=3);return out

def forecast(z,p,ac,d,models,ci):
 n=len(p);f=descriptors(z,p,ac,d);loss=d['loss'].copy();gain=d['gain'].copy();pl=np.zeros_like(loss);pg=pl.copy()
 for side in [0,1]:
  if (ci,side) not in models:continue
  u=z['s']==side
  if not u.any():continue
  sc,heads=models[ci,side];X=sc.transform(f[u].reshape(-1,f.shape[-1]));
  for (prob,reg),v,pr in zip(heads,[loss,gain],[pl,pg]):
   pp=prob.predict_proba(X)[:,1] if not isinstance(prob,float) else np.full(len(X),prob);mm=np.maximum(0,reg.predict(X)) if not isinstance(reg,float) else np.full(len(X),reg);v[u]=np.clip(pp*mm,0,30).reshape(-1,A);pr[u]=pp.reshape(-1,A)
 loss[:,0]=gain[:,0]=0.;return loss,gain,pl,pg

def evaluate(m):
 q=R.raw(m);g=V.gap(q);pre=A7.prefix(q);book=H.priorbank(m,True);teacher=J.load(D/f'teacher_{m-1}.npz');mod=np.load(P.D/f'model_{m}.npz');models=fit(m)
 for path in sorted(D.glob(f'paired_req_{m}_*.npz')):
  tag=path.stem.removeprefix('paired_req_');_,ci,stage=map(int,tag.split('_'));a=J.load(path);ix=a['ix'];parent=a['parent'];ff,ss,r=V.read(m,R.CF[ci],q,g);ff=ff[ix];ss=ss[ix];bb=a['strict'];z,ii=P.proposals(q,pre,ff,ss,parent,bb);X=J.geom(q,z);p,ac,t=P.predict(z,mod['tc'],mod['co1'],mod['ac1'],mod['t1'],1);d=H.distribution(z,X,book,teacher,p,ac,ci);loss,gain,pl,pg=forecast(z,p,ac,d,models,ci);d2=dict(d,loss=loss,gain=gain,cash=gain-loss);rows=[];fore=[];out=dict(ix=ix,parent=parent,strict=bb,HFT06=a['HFT06'],HFT07=parent,HFT09=a['HFT09']);zero=np.zeros(len(ix),'i2');
  for nm in ['strict','HFT07','HFT06','HFT09']:rows+=P.score(q,g,ff,ss,bb,parent,out[nm],zero,nm)
  for nm,dd,variant in [('paired',d,0),('hurdle',d2,0),('hurdle_source',d2,2),('hurdle_blend',dict(d2,cash=.5*d['cash']+.5*d2['cash'],loss=.5*d['loss']+.5*loss),0)]:
   sc=H.make_scores(z,p,ac,dd,variant);rr,sel,st=H.replay(q,g,z,ii,parent,dd,sc);out[nm]=rr;out[nm+'_act']=sel;rows+=P.score(q,g,ff,ss,bb,parent,rr,sel,nm,st)
  k=z['ak'].all(2)&z['ak'][:,0].all(1)[:,None];k[:,0]=False;y=np.maximum(0,-(z['av']-z['av'][:,0:1]).min(2)/100.);v=np.maximum(0,(z['av']-z['av'][:,0:1]).min(2)/100.)
  for nm,pred in [('HFT09',np.maximum(0,-ac[:,:,4])),('paired',d['loss']),('hurdle',loss)]:fore.append(dict(model=nm,n=int(k.sum()),abs_error=float(np.abs(pred[k]-y[k]).sum()),pred=float(pred[k].sum()),observed=float(y[k].sum()),sq_error=float(((pred[k]-y[k])**2).sum())))
  np.savez_compressed(D/f'cost_req_{tag}.npz',**out);pd.DataFrame(rows).assign(month=m,ci=ci,stage=stage,anchors=len(ii)).to_csv(D/f'cost_score_{tag}.csv',index=False);pd.DataFrame(fore).assign(month=m,ci=ci,stage=stage).to_csv(D/f'cost_forecast_{tag}.csv',index=False);(D/f'cost_qa_{tag}.json').write_text(json.dumps(dict(n=len(ix),anchors=len(ii),sha=R.sha(D/f'cost_req_{tag}.npz'))))
 print('COST EVAL',m,len(models),flush=True)
if __name__=='__main__':
 m=int(sys.argv[1]);inputs(m) if sys.argv[2]=='input' else evaluate(m)

import hierarchy as H,research as R
import pathlib,sys,json,hashlib
import numpy as np,pandas as pd
from lightgbm import LGBMRegressor
D=R.D;T=R.T;O=D/'proposals';O.mkdir(exist_ok=True);M=R.M;U=R.U

def prepare(m):
 p=T/f'proposal{m}.npz'
 if p.exists():return dict(np.load(p))
 a=H.load(m);c=dict(np.load(D/f'fit_{m}.npz'));pv,teach=H.target_values(a,m,'bilateral',c);n=len(a['s']);i=np.arange(n);u=pv[:,:,:,:3].min(3)+.8*pv[:,:,:,4]+.1*pv[:,:,:,5]+.2*teach;ac=u.argmax(2).astype('i2');x=[];xx=[];yy=[]
 for s in (0,1):
  j=ac[:,s];v=pv[i,s,j];prob=teach[i,s,j];val=a['y'][i,s,j]/100.;ref=a['ref']/100.;d=val-ref;loss=np.minimum(val,0)-np.minimum(ref,0);y=np.column_stack([d,d.min(1),loss,loss.min(1),(val.min(1)>0),(val.min(1)>=5)]).astype('f4');yy.append(y)
  # Action-dependent calibration inputs from a model frozen BEFORE this month.
  base=np.column_stack([np.ones(n),a['z'][:,s][:,R.P.SUB],np.tanh(a['fast'][:,::3]),a['s']==s,np.eye(4,dtype='f4')[a['g']],np.tanh(a['adv']),np.eye(15,dtype='f4')[j],v,np.tanh(u[i,s,j]),prob,np.tanh(u[i,s,j]-u[i,1-s,ac[:,1-s]])]).astype('f4');x.append(base)
  path=a['path'].reshape(-1,7,10).copy();co=a['co'].reshape(-1,6,2,6);bk=a['books'].reshape(-1,4,2,5)
  if s:path[:,:,[0,1,6]]*=-1;path[:,:,[4,5]]=path[:,:,[5,4]];co=co[:,:,[1,0]];bk=bk[:,:,[1,0]]
  temp=np.column_stack([base,np.tanh(a['lead'][:,s,::5]),np.tanh(path.reshape(n,70)[:,::2]),np.tanh(co.reshape(n,72)[:,::2]),np.tanh(bk.reshape(n,40))]).astype('f4');xx.append(temp)
 tr,ca=M.split(a);k=a['k'][i[:,None],np.array([0,1])[None,:],ac].all((1,2))&a['rk'].all(1);res=dict(f=a['f'],s=a['s'],g=a['g'],ts=a['ts'],ac=ac,x=np.stack(x,1),xx=np.stack(xx,1),y=np.stack(yy,1),valid=k,tr=tr,ca=ca);np.savez(p,**res);(O/f'prep_{m}.json').write_text(json.dumps(dict(month=m,n=n,known=int(k.sum()),train=int((tr&k).sum()),cal=int((ca&k).sum()),sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest())));return res

def fit(hist,kind):
 models=[];train=[]
 for a in hist:
  j=np.flatnonzero(a['tr']&a['valid']);j=np.sort(np.random.default_rng(779+len(train)).choice(j,min(len(j),14000),replace=False));train.append(j)
 for s in [0,1]:
  x=np.concatenate([a['x' if kind=='current' else 'xx'][j,s] for a,j in zip(hist,train)]);y=np.concatenate([a['y'][j,s] for a,j in zip(hist,train)]);# independently estimate worst paired cash and downside change.
  if kind!='nonlinear':models.append(R.solve(x,y,.07))
  else:
   cc=[]
   for col in [3,7]:
    v=LGBMRegressor(n_estimators=70,num_leaves=15,max_depth=4,learning_rate=.05,min_child_samples=80,reg_lambda=10,verbosity=-1,n_jobs=2,random_state=5580+s);v.fit(x,y[:,col]);cc.append(v)
   models.append(cc)
 return models

def score(a,models,kind):
 v=[]
 for s in [0,1]:
  x=a['x' if kind=='current' else 'xx'][:,s]
  if kind=='nonlinear':p=np.column_stack([z.predict(x) for z in models[s]])
  else:p=(x@models[s])[:,[3,7]]
  v.append(p)
 return np.stack(v,1)

def nom(a,p,penalty):
 u=p[:,:,0]+penalty*p[:,:,1];s=u.argmax(1);i=np.arange(len(s));return s*15+a['ac'][i,s],u[i,s]

def run(m):
 a=H.load(m);n=len(a['s']);i=np.arange(n);s=a['s'];fallback=(s.copy(),a['rq'].copy(),np.full(n,-1,'i2'));pol={'strict':fallback};z=np.load(D/'menu'/f'decisions_{m}.npz');pol['range04']=tuple(z['range04_'+q] for q in ['side','request','nomination']);z.close();rows=[];co={};fore=[];kinds=['current','temporal','nonlinear']
 if m>1:pa=prepare(m);assert np.array_equal(pa['f'],a['f'])
 if m>2:
  old=H.load(m-1);po=prepare(m-1);hist=[prepare(j) if j!=m-1 else po for j in range(max(2,m-3),m)]
  for kind in kinds:
   models=fit(hist,kind);p0=score(po,models,kind);p=score(pa,models,kind);k=pa['valid'];l=pa['y'][:,:, [3,7]];fore.append(dict(month=m,model=kind,n=int(k.sum()),cash_mae=float(np.abs(p[k,:,0]-l[k,:,0]).mean()),loss_delta_mae=float(np.abs(p[k,:,1]-l[k,:,1]).mean())))
   for pen in [0,.75]:
    name=f'proposal_{kind}'+('_loss' if pen else '_cash');tab,rr=R.cal(old,nom(po,p0,pen),strict=bool(pen));j,sc=nom(pa,p,pen);use=sc>tab[a['g'],s];pol[name]=(np.where(use,j//15,s).astype('i1'),np.where(use,a['req'][i,j//15,j%15],a['rq']).astype('i4'),np.where(use,j,-1).astype('i2'));co[name+'_threshold']=tab
    for row in rr:row.update(month=m,model=name);rows.append(row)
   if kind=='nonlinear':
    for si,mods in enumerate(models):
     for ci,v in enumerate(mods):v.booster_.save_model(str(O/f'nonlinear_{m}_{si}_{ci}.txt'))
   else:
    for si,v in enumerate(models):co[f'{kind}{si}']=v
  np.savez_compressed(O/f'fit_{m}.npz',**co);pd.DataFrame(rows).to_csv(O/f'cal_{m}.csv',index=False);pd.DataFrame(fore).to_csv(O/f'forecast_{m}.csv',index=False)
 else:
  for kind in kinds:
   for suf in ['cash','loss']:pol[f'proposal_{kind}_{suf}']=fallback
 U.D=O;U.grade(m,a,pol);files=[O/'menu'/f'{k}_{m}.{e}' for k,e in [('score','csv'),('decisions','npz'),('period','csv.gz'),('side','csv'),('qa','csv')]];(O/f'done_{m}.json').write_text(json.dumps({str(f.relative_to(D)):hashlib.file_digest(f.open('rb'),'sha256').hexdigest() for f in files}));print('SEALED PROPOSALS',m,flush=True)
if __name__=='__main__':run(int(sys.argv[1]))

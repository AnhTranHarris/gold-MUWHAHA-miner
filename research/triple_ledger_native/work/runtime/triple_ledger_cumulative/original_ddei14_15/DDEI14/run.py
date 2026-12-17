import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',DDEI_RAW=os.getenv('DDEI_RAW','/tmp/ddei07raw'))
import sys,pathlib,importlib.util,json,ctypes as C,hashlib
import numpy as np,pandas as pd,lightgbm as lgb
from scipy.optimize import minimize_scalar
D=pathlib.Path(__file__).resolve().parent;sp=importlib.util.spec_from_file_location('d13',D.parent/'DDEI13'/'run.py');B=importlib.util.module_from_spec(sp);sp.loader.exec_module(B);A=B.A;R=A.R
L=C.CDLL(str(D/'phase.so'));P=C.c_void_p;L.phase.argtypes=[P,C.c_int,P,P,P,C.c_int,P];ptr=lambda x:x.ctypes.data
FAMS=['base','phase','formation','ledger']; POL=['direct','joint','independent','ledger'];AGES=[2,4];LAT=[0,250,1000];EPS=1e-9

def read(p):
 with np.load(p) as z:return dict(z)
def phase(q,z):
 f=np.ascontiguousarray(z['f'],'i4');s=np.ascontiguousarray(z['s'],'i1');o=np.ascontiguousarray(z['o'][:,AGES],'i4');x=np.zeros((len(f),2,20),'f4');L.phase(ptr(q),len(q),ptr(f),ptr(s),ptr(o),len(f),ptr(x));return x

def prov(z):
 t=z['trace'];p=np.zeros(len(t),'i1');p[t[:,1]>0]=1;k=(t[:,0]>0)&(t[:,1]==0);p[k]=2+np.argmax(t[k,13:17],axis=1);return p

def rows(q,z,source=False):
 # inference rows are observable even if the future fill or label is missing
 i,k=np.where(z['o'][:,AGES]>0);j=np.asarray(AGES)[k];o=z['o'][i,j];pre=(z['r'][i]<=0)|(o<z['r'][i]);x=z['x'][i,j];p=prov(z)[i];ph=phase(q,z)[i,k];side=z['s'][i];base=np.column_stack((x,k,side)).astype('f4');xx=np.column_stack((base,np.tanh(ph))).astype('f4');ff=np.column_stack((xx,np.eye(6,dtype='f4')[p])).astype('f4');rel=z['rel'][i];y=np.stack([z['y'][i,j,2,l,4]+1 for l in (0,2)],axis=1);valid=np.stack([z['yk'][i,j,2,l] for l in (0,2)],axis=1)&(np.abs(rel[:,None])==1);joint=y+3*(rel[:,None]==1);known=z['k'][i,j]&z['bk'][i];delta=(z['v'][i,j]-z['base'][i])/100.;return dict(i=i,k=k,j=j,o=o,pre=pre,role=(x[:,0]>0).astype('i1'),side=side,base=base,phase=xx,formation=ff,ledger=np.column_stack((ff,np.full(len(i),int(source),'f4'))),rel=rel,y=y,joint=joint.astype('i4'),valid=valid,known=known,delta=delta,time=z['time'][i],p=p)
def feat(a,f,l):return np.column_stack((a[f],np.full(len(a['i']),l,'f4'))).astype('f4')
def flatten(a,f,mask):
 X=[];Y=[]
 for l in (0,1):
  u=mask&a['valid'][:,l];X.append(feat(a,f,l)[u]);Y.append(a['joint'][u,l])
 return np.vstack(X),np.concatenate(Y)
def temp(p,t):
 z=np.log(np.clip(p,EPS,1))/t;z-=z.max(1)[:,None];e=np.exp(z);return e/e.sum(1)[:,None]
def fit(a,src,c1,c2):
 models={};temper={};qa=[]
 for f in FAMS:
  X,y=flatten(a,f,a['time']<c1-32000);w=np.ones(len(y),'f4')
  if f=='ledger':
   xx,yy=flatten(src,f,(src['time']<c1-32000)&src['pre']);X=np.vstack((X,xx));y=np.r_[y,yy];w=np.r_[w,np.full(len(yy),.5,'f4')]
  clf=lgb.LGBMClassifier(objective='multiclass',num_class=6,n_estimators=55,num_leaves=15,max_depth=5,min_child_samples=70,reg_lambda=5,learning_rate=.06,n_jobs=2,verbosity=-1,random_state=1414,force_col_wise=True);assert np.array_equal(np.unique(y),np.arange(6));clf.fit(X,y,sample_weight=w);b=clf.booster_;Xc,yc=flatten(a,f,(a['time']>=c1)&(a['time']<c2-32000));p=b.predict(Xc,num_threads=2);loss=lambda t: -np.log(np.clip(temp(p,t)[np.arange(len(yc)),yc],EPS,1)).mean();t=float(minimize_scalar(loss,bounds=(.5,4),method='bounded').x);models[f]=b;temper[f]=t;bb=lgb.Booster(model_str=b.model_to_string());np.testing.assert_allclose(bb.predict(Xc[:100]),p[:100]);qa.append(dict(model=f,train=len(y),temperature=t,cal=len(yc),nll_raw=loss(1),nll_cal=loss(t)))
 return models,temper,qa

def predict(a,models,T):
 p={f:np.stack([temp(b.predict(feat(a,f,l),num_threads=2),T[f]) for l in (0,1)],1) for f,b in models.items()};q=p['formation'].reshape(-1,2,2,3);p['independent']=(q.sum(3,keepdims=True)*q.sum(2,keepdims=True)).reshape(-1,2,6);return p

def action_features(a,p,f):
 x=np.tanh(a['formation']);return np.column_stack((np.ones(len(x),'f4'),x,x[:,0:1]*x[:,1:],p[f].reshape(-1,12) if f!='direct' else np.empty((len(x),0)))).astype('f4')
def action_fit(a,p,c1,c2):
 out={}
 for f in POL:
  X=action_features(a,p,'formation' if f=='joint' else f);t=(a['time']>=c1)&(a['time']<c2-32000)&a['pre'];d=np.clip(a['delta'],-15,15);y=np.column_stack((d,d*(a['rel']==1)[:,None]));
  for role in (0,1):
   for side in (0,1):
    v=t&(a['role']==role)&(a['side']==side);k=v&a['known'].all(1);out[f,role,side]=(A.A.ridge(X[k],y[k].astype('f4')),A.A.ridge(X[v],a['known'][v].all(1)[:,None].astype('f4')))
 return out

def action_pred(a,p,co):
 out={}
 for f in POL:
  X=action_features(a,p,'formation' if f=='joint' else f);v=np.full(len(X),-1e9);cov=np.zeros(len(X));
  for role in (0,1):
   for side in (0,1):
    k=(a['role']==role)&(a['side']==side);b,c=co[f,role,side];d=X[k]@b;v[k]=d[:,:3].min(1)+.5*np.minimum(0,d[:,3:].min(1));cov[k]=(X[k]@c).ravel()
  out[f]=np.where((cov>=.90)&a['pre'],v,-1e9)
 return out

def choose(z,a,v,th):
 hit=(v>np.asarray(th)[a['role']]);rr=z['r'].copy();ii=np.flatnonzero(hit);best=np.full(len(rr),len(a['i']),'i4');np.minimum.at(best,a['i'][ii],ii);ok=best<len(a['i']);rr[ok]=a['o'][best[ok]];return rr

def score(q,gap,z,r,mask,lat):return R.score(q,gap,{**z,'rel':np.where(z['rel']==9,0,z['rel'])},r,mask,lat)
def gates(q,gap,z,a,v,c2):
 out={};cr=[];mask=z['time']>=c2
 for f in POL:
  for preserve in (0,1):
   th=[]
   for role in (0,1):
    best=0;bt=1e9
    for t in (0,.1,.25,.5,1.):
     h=[1e9,1e9];h[role]=t;r=choose(z,a,v[f],h);ss=[score(q,gap,z,r,mask,l) for l in LAT];worst=min(s['delta'] for s in ss);sup=min(s['sup_delta'] for s in ss);lost=max(s['lost'] for s in ss);n=ss[0]['changes'];cr.append(dict(model=f,preserve=preserve,role=role,t=t,n=n,worst=worst,superior=sup,lost=lost));
     if n>=15 and lost==0 and worst>best and (not preserve or sup>=0):best=worst;bt=t
    th.append(bt)
   out[f,preserve]=th
 return out,cr

def indices(m,ci,n,wide=False):
 old=np.r_[B.indices(m,ci,n),*A.indices(m,ci,n),*A.A.choose_indices(m,ci,n),R.sample(m,ci,n,'fit'),R.sample(m,ci,n,'wide')];av=np.setdiff1d(np.arange(n),old);perm=np.random.default_rng(141400+m*100+ci).permutation(av);a=2000 if ci==0 else 600 if ci<4 else 1000;b=4000 if ci==0 else 1200 if ci<4 else 1800;return np.sort(perm[a:a+b] if wide else perm[:a])

def metrics(a,p,model,month,c,kind):
 out=[]
 for l in (0,1):
  y=a['joint'][:,l];pp=p[:,l];ok=a['valid'][:,l]&a['pre'];q=pp.reshape(-1,2,3);yd=(y//3);ye=y%3;Brier=((pp-np.eye(6)[y])**2).sum(1);NLL=-np.log(np.clip(pp[np.arange(len(y)),y],EPS,1));bd=(q[:,1,:].sum(1)-yd)**2;be=((q.sum(1)-np.eye(3)[ye])**2).sum(1);jointgood=q[:,1,2];
  for k in (0,1):
   for role in (0,1):
    for pr in (-1,0,1,2,3,4,5):
     u=ok&(a['k']==k)&(a['role']==role)&((a['p']==pr) if pr>=0 else True);n=int(u.sum());
     if n:out.append(dict(month=month,config=c,kind=kind,model=model,lat=1000*l,age=[5,12][k],positive=role,provenance=pr,n=n,joint_brier=Brier[u].sum(),nll=NLL[u].sum(),direction_brier=bd[u].sum(),event_brier=be[u].sum(),actual_sup_fav=int((u&(y==5)).sum()),pred_sup_fav=jointgood[u].sum(),high=int((u&(jointgood>=.65)).sum()),high_correct=int((u&(jointgood>=.65)&(y==5)).sum())))
 return out

def main(m):
 q0=R.raw(m-1);gap0=np.r_[0,np.cumsum(np.diff(q0['t'])>2000,dtype='i4')];z0=read(A.W/f'fit_{m-1}.npz');zs=read(A.W/f'src_{m-1}.npz');a=rows(q0,z0);s=rows(q0,zs,True);days=np.unique(z0['time']//86400000);c1=int(days[max(1,int(len(days)*.5))])*86400000;c2=int(days[max(2,int(len(days)*.75))])*86400000;mods,T,fitqa=fit(a,s,c1,c2);p=predict(a,mods,T);co=action_fit(a,p,c1,c2);v=action_pred(a,p,co);gt,cal=gates(q0,gap0,z0,a,v,c2);del q0,gap0,z0,zs,a,s,p,v
 q=R.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];fo=[];sc=[];qa=[];dec={}
 for ci,c in enumerate(R.CF+['source']):
  f,ss,r,nver=A.source_or_frozen(m,c,q,gap)
  for wide in (False,True):
   kind='wide' if wide else 'initial';ix=indices(m,ci,len(f),wide)
   if len(ix)==0:
    qa.append(dict(month=m,config=c,kind=kind,paths=0,verified=nver,rows=0,covered=0,ties=0,unknown=0,prefix=0,exec=0,labels=0));continue
   z=A.make(m,c,q,gap,f,ss,r,ix);a=rows(q,z,c=='source')
   if len(a['i'])==0:
    qa.append(dict(month=m,config=c,kind=kind,paths=len(ix),verified=nver,rows=0,covered=0,ties=0,unknown=0,prefix=0,exec=0,labels=0));continue
   pp=predict(a,mods,T);v=action_pred(a,pp,co);n,ec,yc=A.qa(q,gap,z);prefix=0;ph=phase(q,z)
   for j in np.random.default_rng(1414).choice(len(ix),min(12,len(ix)),replace=False):
    for k,kk in enumerate(AGES):
     o=z['o'][j,kk];
     if o<=0:continue
     a0=int(z['f'][j]);zz={key:z[key][j:j+1].copy() for key in ('f','s','o')};zz['o'][0,AGES[1-k]]=-1;np.testing.assert_array_equal(phase(q[:a0+o+1],zz)[0,k],ph[j,k]);prefix+=20
   qa.append(dict(month=m,config=c,kind=kind,paths=len(ix),verified=nver,rows=len(a['i']),covered=int((a['valid']&a['pre'][:,None]).sum()),ties=int((a['rel']==0).sum()),unknown=int((a['rel']==9).sum()),prefix=n+prefix,exec=ec,labels=yc))
   for name,p in pp.items():fo.extend(metrics(a,p,name,m,c,kind))
   if c=='source':continue
   for name,vs in v.items():
    for pr in (0,1):
     th=gt[name,pr];
     for role in ('profit','loss','combined'):
      h=th.copy();
      if role=='profit':h[0]=1e9
      if role=='loss':h[1]=1e9
      rr=choose(z,a,vs,h);pol=f'{name}_{pr}_{role}';j=np.flatnonzero(rr!=z['r']);dec[f'{c}_{kind}_{pol}_ix']=ix[j];dec[f'{c}_{kind}_{pol}_r']=rr[j]
      for lat in LAT:sc.append(dict(month=m,config=c,kind=kind,policy=pol,lat=lat,**score(q,gap,z,rr,np.ones(len(ix),bool),lat)))
   print(m,c,kind,len(ix),flush=True)
 for nm,ls in [('forecast',fo),('score',sc),('qa',qa),('cal',cal),('fitqa',fitqa)]:pd.DataFrame(ls).to_csv(D/f'{nm}_{m}.csv',index=False)
 (D/f'models_{m}.json').write_text(json.dumps({'models':{f:b.model_to_string() for f,b in mods.items()},'temperatures':T,'gates':{str(k):v for k,v in gt.items()},'cuts':[c1,c2]}));np.savez_compressed(D/f'action_{m}.npz',**{f'{f}_{r}_{s}_{j}':v for (f,r,s),a in co.items() for j,v in enumerate(a)});np.savez_compressed(D/f'decisions_{m}.npz',**dec);files=[p for p in D.glob(f'*_{m}.*') if p.name!=f'complete_{m}.json'];(D/f'complete_{m}.json').write_text(json.dumps({p.name:R.sha(p) for p in files}));print('SEALED',m,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))

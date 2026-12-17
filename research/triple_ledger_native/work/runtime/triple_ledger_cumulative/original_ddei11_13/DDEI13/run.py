import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',DDEI_RAW=os.environ.get('DDEI_RAW','/tmp/ddei07raw'))
import sys,pathlib,importlib.util,json
import numpy as np,pandas as pd,lightgbm as lgb
from scipy.optimize import minimize_scalar
D=pathlib.Path(__file__).resolve().parent;sp=importlib.util.spec_from_file_location('ddei11_run',D.parent/'DDEI11'/'run.py');A=importlib.util.module_from_spec(sp);sp.loader.exec_module(A);R=A.R
AGES=[2,4]; H=[1,2]; L=[0,2]; BS=[1,2,3]; FAMS=['actual_nonlinear','entry_nonlinear','ledger_transfer'];EPS=1e-8
# Each model sees explicit horizon, delay, barrier and observed age, not hindsight class. Side-specific models.
def rows(z,mask,source=False):
 # columns: path, stage, horizon, latency, barrier
 i,k,h,l,b=np.meshgrid(np.flatnonzero(mask),AGES,H,L,BS,indexing='ij');i,k,h,l,b=map(np.ravel,(i,k,h,l,b));keep=(z['o'][i,k]>0)&z['yk'][i,k,h,l]
 if source:keep&=(z['o'][i,k]<z['r'][i])
 i,k,h,l,b=[a[keep] for a in (i,k,h,l,b)];v=z['y'][i,k,h,l,2+b];y=(v+1).astype('i4');x=z['x'][i,k];side=z['s'][i];pos=(x[:,0]>0).astype('i1');context=np.column_stack((k/8.,h/2.,l/2.,A.LEVEL[b]/200.,pos)).astype('f4');base=np.column_stack((x,context)).astype('f4');tr=z['trace'][i];domain=np.full((len(i),1),int(source),'f4');return dict(i=i,k=k,h=h,l=l,b=b,y=y,x=base,trace=tr,domain=domain,side=side,pos=pos)
def features(z,fam,ix):
 x=z['x'][ix]
 if fam=='entry_nonlinear':return np.column_stack((x,z['trace'][ix])).astype('f4')
 if fam=='ledger_transfer':return np.column_stack((x,z['domain'][ix])).astype('f4')
 return x

def ids(z):return (((((z['k']*3+z['h'])*3+z['l'])*4+z['b'])*2+z['side'])*2+z['pos']).astype('i4')
G=8*3*3*4*2*2

def empirical(z):
 g=ids(z);prior=np.bincount(z['y'],minlength=3).astype(float)+1;prior/=prior.sum();n=np.zeros((G,3));np.add.at(n,(g,z['y']),1);return (n+30*prior)/(n.sum(1)[:,None]+30)

def temperature(p,t):
 v=np.log(np.clip(p,EPS,1))/t;v-=v.max(1)[:,None];v=np.exp(v);return v/v.sum(1)[:,None]
def fit(z,src):
 days=np.unique(z['time']//86400000);cut=int(days[max(1,int(len(days)*.65))])*86400000;fit=rows(z,z['time']<cut-32000);cal=rows(z,z['time']>=cut);teacher=rows(src,src['time']<cut-32000,True);pri=empirical(fit);mods={};temps={};cr=[]
 for fam in FAMS:
  for s in (0,1):
   ix=np.flatnonzero(fit['side']==s);X=features(fit,fam,ix);y=fit['y'][ix];w=np.ones(len(ix),'f4')
   if fam=='ledger_transfer':
    ii=np.flatnonzero(teacher['side']==s);X=np.vstack((X,features(teacher,fam,ii)));y=np.r_[y,teacher['y'][ii]];w=np.r_[w,np.full(len(ii),.5,'f4')]
   clf=lgb.LGBMClassifier(objective='multiclass',num_class=3,n_estimators=70,learning_rate=.05,num_leaves=15,max_depth=5,min_child_samples=120,reg_lambda=5,verbosity=-1,n_jobs=2,random_state=127,force_col_wise=True);clf.fit(X,y,sample_weight=w);mods[fam,s]=clf.booster_;j=np.flatnonzero(cal['side']==s);pp=mods[fam,s].predict(features(cal,fam,j),num_threads=2);yy=cal['y'][j];loss=lambda t:-np.log(np.clip(temperature(pp,t)[np.arange(len(yy)),yy],EPS,1)).mean();T=minimize_scalar(loss,bounds=(.5,4),method='bounded').x;temps[fam,s]=float(T);cr.append(dict(model=fam,side=s,train=len(y),cal=len(j),temperature=T,nll_raw=loss(1),nll_cal=loss(T)))
 return pri,mods,temps,cr

def pred(z,pri,mods,temps):
 p={'empirical':pri[ids(z)]}
 for fam in FAMS:
  a=np.zeros((len(z['y']),3),'f8')
  for s in (0,1):
   ix=np.flatnonzero(z['side']==s);a[ix]=temperature(mods[fam,s].predict(features(z,fam,ix),num_threads=2),temps[fam,s])
  p[fam]=a
 return p

def indices(m,ci,n):
 old=np.r_[*A.indices(m,ci,n),*A.A.choose_indices(m,ci,n),R.sample(m,ci,n,'fit'),R.sample(m,ci,n,'wide')];av=np.setdiff1d(np.arange(n),old);return np.sort(np.random.default_rng(131300+m*100+ci).choice(av,min(len(av),5000 if ci==0 else 1500),replace=False))

def main(m):
 with np.load(A.W/f'fit_{m-1}.npz') as z:fitz={k:z[k] for k in z.files}
 with np.load(A.W/f'src_{m-1}.npz') as z:src={k:z[k] for k in z.files}
 pri,mods,temps,cr=fit(fitz,src);del fitz,src;q=R.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');rowsout=[];sel=[];qa=[];cal=pd.DataFrame(cr);sv={}
 for ci,c in enumerate(R.CF+['source']):
  f,s,r,nver=A.source_or_frozen(m,c,q,gap);ix=indices(m,ci,len(f));z=A.make(m,c,q,gap,f,s,r,ix);n,ec,yc=A.qa(q,gap,z);a=rows(z,np.ones(len(ix),bool),c=='source');p=pred(a,pri,mods,temps);y=a['y'];Y=np.eye(3)[y];rel=z['rel'][a['i']];qa.append(dict(month=m,config=c,paths=len(ix),observations=len(y),prefix=n,execution=ec,labels=yc,verified=nver))
  # Direct diagnostic: high-confidence adverse/favorable race, preserve the hindsight direction only for attribution.
  for fam,pp in p.items():
   assert np.allclose(pp.sum(1),1);assert np.all(pp>=0);B=(pp-Y)**2;nl=-np.log(np.clip(pp[np.arange(len(y)),y],EPS,1));pr=pp.argmax(1)
   for k in AGES:
    for h in H:
     for l in L:
      for b in BS:
       for pos in (0,1):
        j=(a['k']==k)&(a['h']==h)&(a['l']==l)&(a['b']==b)&(a['pos']==pos);n0=int(j.sum());rowsout.append(dict(month=m,config=c,model=fam,age=int(A.AGES[k]),horizon=[2,5,30][h],lat=A.LAT[l],bar=int(A.LEVEL[b]),positive=pos,n=n0,brier=float(B[j].sum()),nll=float(nl[j].sum()),correct=int((pr[j]==y[j]).sum()),actual_fav=int((y[j]==2).sum()),actual_adv=int((y[j]==0).sum()),pred_fav=float(pp[j,2].sum()),pred_adv=float(pp[j,0].sum())))
        for cls in (0,2):
         for cut in (.50,.65,.80):
          u=j&(pp[:,cls]>=cut);known=u&(rel!=9);sel.append(dict(month=m,config=c,model=fam,age=int(A.AGES[k]),horizon=[2,5,30][h],lat=A.LAT[l],bar=int(A.LEVEL[b]),positive=pos,cls=cls,threshold=cut,n=int(u.sum()),correct=int((u&(y==cls)).sum()),strict=int(known.sum()),superior=int((known&(rel==1)).sum()),inferior=int((known&(rel==-1)).sum()),predicted=float(pp[u,cls].sum())))
  print(m,c,len(ix),len(y),flush=True)
 for nm,data in [('forecast',rowsout),('selective',sel),('qa',qa),('cal',cr)]:pd.DataFrame(data).to_csv(D/f'{nm}_{m}.csv',index=False)
 for (fam,s),v in mods.items():sv[f'{fam}_{s}']=v.model_to_string();(D/f'models_{m}.json').write_text(json.dumps({'models':sv,'temps':{f'{fam}_{s}':v for (fam,s),v in temps.items()}}));np.savez_compressed(D/f'priors_{m}.npz',pri=pri)
 files=[D/f'{nm}_{m}.{ext}' for nm,ext in [('forecast','csv'),('selective','csv'),('qa','csv'),('cal','csv'),('models','json'),('priors','npz')]];(D/f'complete_{m}.json').write_text(json.dumps({p.name:R.sha(p) for p in files}));print('SEALED',m,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))

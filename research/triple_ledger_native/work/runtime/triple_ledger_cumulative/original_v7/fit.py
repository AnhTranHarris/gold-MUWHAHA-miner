"""Separate actual-side, perfect-positive, and paired forensic correction heads. No target input to inference."""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='2'
import numpy as np,pandas as pd,joblib,json
from pathlib import Path
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from lightgbm import LGBMRegressor
O=Path(__file__).parent;T=Path('/tmp/aovl7');P=Path('/tmp/aovl6');V=Path('/tmp/aovl5')
R=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('sel','<i4'),('base_side','<i4'),('group','<i4',(5,)),('p','<f4',(12,)),('y','<i4',(2,))],align=True)
U=np.dtype([('side','<i4'),('score','<f4'),('actual','<f4'),('virt','<f4')]);F=192
names=['Stream_experts','Dual_disagreement','Side_authority','Stream_joint']
def load(m):
 a=np.fromfile(P/f'input{m}.bin',R);o=[np.fromfile(P/f'm{m}_{k}.bin',U) for k in names];z=np.load(V/f'pred{m}.npz');s=np.memmap(P/f'stream{m}.bin','f4','r').reshape(-1,54);g=np.memmap(T/f'geometry{m}.bin','f4','r').reshape(-1,F);assert len(a)==len(g)==len(s)
 # Static/legacy parent advisors are read-only shadow outputs, not the new execution book.
 x=np.column_stack([a['p'],s,g,z['context'],*[np.column_stack([v['score'],v['actual'],v['virt']]) for v in o]])
 assert np.isfinite(x).all();return a,o,x.astype('f4')
def sidecols(s):
 # Retain joint quote context, but give each side a separate vocabulary of directional geometry.
 # BUY focuses on signed Bid, SELL on signed Ask. Include selected opposite-side rejection geometry.
 return np.r_[np.arange(66),[66+24*w+12*s+j for w in range(8) for j in range(12)],[66+24*w+12*(1-s)+j for w in range(8) for j in [1,4,6,9]],np.arange(258,278)]
def basis(x,sc):
 z=np.clip(sc.transform(x),-5,5);return np.column_stack([z,np.tanh(z),np.minimum(z*z,9)]).astype('f4')
def reg(x,y,seed):
 return LGBMRegressor(n_estimators=48,num_leaves=23,min_child_samples=180,learning_rate=.08,max_bin=63,reg_lambda=4.,feature_fraction=.8,verbosity=-1,n_jobs=2,random_state=seed).fit(x,y)
def train():
 xs=[];ys=[];ss=[];rng=np.random.default_rng(1730)
 for m in range(1,5):
  a,o,x=load(m);s=o[0]['side'];i=np.flatnonzero((s>=0)&(a['valid']>0));i=np.sort(rng.choice(i,min(len(i),15000),replace=False));xs.append(x[i]);ys.append(a['y'][i]);ss.append(s[i]);print('sample',m,len(i),flush=True)
 x=np.concatenate(xs);y=np.concatenate(ys);s=np.concatenate(ss);models={};rc=[];j=np.arange(len(s));v=y[j,s];alt=y[j,1-s];b=y.argmax(1);perfect=(y.max(1)>0)&(y[:,0]!=y[:,1]);
 for side in range(2):
  c=sidecols(side);xx=x[:,c];k=s==side;sc=StandardScaler().fit(xx[k]);zz=basis(xx[k],sc);m=Ridge(alpha=450.).fit(zz,np.column_stack([v[k]>0,np.arcsinh(v[k]/100.)]));models[f'actual{side}']=(c,sc,m);rc.append(dict(head=f'actual{side}',rows=int(k.sum()),source='executed grades only'))
  # Perfect-positive book only, separate side-specific geometry and coefficients.
  sc=StandardScaler().fit(xx[perfect]);m=Ridge(alpha=650.).fit(basis(xx[perfect],sc),(b[perfect]==side).astype('f4'),sample_weight=np.minimum(4,1+np.abs(y[perfect,1]-y[perfect,0])/100.));models[f'perfect{side}']=(c,sc,m);rc.append(dict(head=f'perfect{side}',rows=int(perfect.sum()),source='positive unique best side only'))
  # Paired forensic teacher (not a second executed trade): direct win delta and bounded cash delta.
  # Conditional on parent's side. Two genuinely different model families.
  k=s==side;targets=np.column_stack([(alt[k]>0).astype('f4')-(v[k]>0).astype('f4'),np.arcsinh((alt[k]-v[k])/100.)]);sc=StandardScaler().fit(x[k]);m=Ridge(alpha=800.).fit(basis(x[k],sc),targets);models[f'contrast{side}']=(sc,m);rc.append(dict(head=f'contrast{side}',rows=int(k.sum()),source='paired forensic oracle'))
  models[f'tree{side}']=[reg(x[k],targets[:,i],1730+10*side+i) for i in range(2)];rc.append(dict(head=f'tree{side}',rows=int(k.sum()),source='paired forensic oracle'))
  print('fit side',side,flush=True)
 joblib.dump(models,O/'heads.joblib');pd.DataFrame(rc).to_csv(O/'training_receipt.csv',index=False);return models
# Output 14 floats: actual hit 0,1; actual payoff 2,3; virtual 4,5; paired ridge win/cash and tree win/cash 6..9; four parent scores 10..13.
def score(m,H):
 a,o,x=load(m);p=np.zeros((len(a),14),'f4');s=(o[0]['score']>0).astype(int);s[o[0]['side']>=0]=o[0]['side'][o[0]['side']>=0]
 for k in range(2):
  c,sc,model=H[f'actual{k}'];pred=model.predict(basis(x[:,c],sc));p[:,k]=np.clip(pred[:,0],.01,.99);p[:,2+k]=pred[:,1]
  c,sc,model=H[f'perfect{k}'];p[:,4+k]=np.clip(model.predict(basis(x[:,c],sc)),.01,.99)
  ix=np.flatnonzero(s==k);sc,model=H[f'contrast{k}'];p[ix,6:8]=model.predict(basis(x[ix],sc));p[ix,8:10]=np.column_stack([h.predict(x[ix]) for h in H[f'tree{k}']]);
 for j,v in enumerate(o):p[:,10+j]=v['score']
 assert np.isfinite(p).all();p.tofile(T/f'heads{m}.bin');print('scored',m,len(p),flush=True)
if __name__=='__main__':
 H=joblib.load(O/'heads.joblib') if (O/'heads.joblib').exists() else train()
 for m in range(1,10):
  if not (T/f'heads{m}.bin').exists():score(m,H)

"""Expanding chronological refit. New models use only prior months; inherited advisors may be in-sample."""
import os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[k]='2'
import numpy as np,pandas as pd,joblib
from pathlib import Path
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
T=Path('/tmp/aovl8');P=Path('/tmp/aovl7');O=Path(__file__).parent
R=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('sel','<i4'),('base_side','<i4'),('group','<i4',(5,)),('p','<f4',(12,)),('y','<i4',(2,))],align=True)
U=np.dtype([('side','<i4'),('score','<f4'),('actual','<f4'),('virt','<f4')]);F=72
# For each schedule, exact executed parent plus 3 auxiliary advice streams.
PARENT=['R19_tree','R19_tree']; roots=[P,P/'broad_run']
def data(m,mode):
 a=np.fromfile(P/f'input{m}.bin',R);b=np.fromfile(roots[mode]/f'm{m}_R19_tree.bin',U);h=np.fromfile(roots[mode]/f'heads{m}.bin','f4').reshape(-1,14)
 raw=np.memmap(T/f'm{m}.feat','f4','r').reshape(-1,F);g=np.memmap(P/f'geometry{m}.bin','f4','r').reshape(-1,192);assert len(a)==len(b)==len(raw)==len(g)==len(h)
 # Signed exact quote-event features + sampled physical geometry; no outcome fields.
 cols=[24*w+12*s+j for w in range(8) for s in range(2) for j in (0,1,3,5,6,9)]
 s=np.where(b['side']>=0,b['side'],(b['score']>0).astype(int))
 x=np.column_stack([raw,g[:,cols],a['p'][:,1:3],h,b['score'],b['actual'],b['virt']]).astype('f4');assert np.isfinite(x).all()
 return a,b,s,x

def basis(x,sc):
 z=np.clip(sc.transform(x),-5,5);return np.column_stack([z,np.tanh(z),np.minimum(z*z,9)]).astype('f4')
def train(x,y,s):
 model={};v=y[np.arange(len(y)),s];alt=y[np.arange(len(y)),1-s];best=y.argmax(1);perfect=(y.max(1)>0)&(y[:,0]!=y[:,1]);
 for side in (0,1):
  k=s==side;target=np.column_stack([(v[k]<=0)&(alt[k]>0),(v[k]>0)&(alt[k]<=0),np.arcsinh((alt[k]-v[k])/100.)]);
  # raw-only model versus joint adviser model: distinct mechanisms, identical labels
  for tag,c in [('raw',np.arange(168)),('joint',np.arange(x.shape[1]))]:
   sc=StandardScaler().fit(x[k][:,c]);m=Ridge(alpha=900.).fit(basis(x[k][:,c],sc),target);model[tag+str(side)]=(c,sc,m)
  # Actual book learns selected side only. Perfect book receives unique positive best side.
  c=np.r_[np.arange(168),168+side];sc=StandardScaler().fit(x[k][:,c]);m=Ridge(alpha=850.).fit(basis(x[k][:,c],sc),np.column_stack([v[k]>0,np.arcsinh(v[k]/100.)]));model['actual'+str(side)]=(c,sc,m)
  sc=StandardScaler().fit(x[perfect][:,c]);m=Ridge(alpha=1100.).fit(basis(x[perfect][:,c],sc),(best[perfect]==side).astype('f4'));model['perfect'+str(side)]=(c,sc,m)
 return model

def pred(x,s,H):
 p=np.zeros((len(s),12),'f4')
 if H is None:return p
 for side in (0,1):
  i=np.flatnonzero(s==side)
  for j,tag in [(0,'raw'),(3,'joint')]:
   c,sc,m=H[tag+str(side)];p[i,j:j+3]=m.predict(basis(x[i][:,c],sc))
  c,sc,m=H['actual'+str(side)];p[:,6+2*side:8+2*side]=m.predict(basis(x[:,c],sc))
  c,sc,m=H['perfect'+str(side)];p[:,10+side]=m.predict(basis(x[:,c],sc))
 p[:,:2]=np.clip(p[:,:2],0,1);p[:,3:5]=np.clip(p[:,3:5],0,1);assert np.isfinite(p).all();return p

def run(mode):
 X=[];Y=[];S=[];receipts=[];rng=np.random.default_rng(2800+mode)
 for m in range(1,10):
  a,b,s,x=data(m,mode);H=None if not X else train(np.concatenate(X),np.concatenate(Y),np.concatenate(S));p=pred(x,s,H);p.tofile(T/f'p{mode}_{m}.bin');
  if H is not None:joblib.dump(H,O/f'heads_{mode}_{m}.joblib',compress=3)
  receipts.append(dict(schedule=mode,month=m,prior_rows=sum(map(len,S)),prior_months=m-1,scored=len(s)));print('scored',mode,m,len(s),flush=True)
  # Last 32 seconds of month omitted conservatively, preventing crossing the month boundary.
  i=np.flatnonzero((b['side']>=0)&(a['valid']>0)&(a['t']+32000<a['dt'][-1]));i=np.sort(rng.choice(i,min(len(i),6000),replace=False));X.append(x[i]);Y.append(a['y'][i]);S.append(s[i])
 pd.DataFrame(receipts).to_csv(O/f'training_{mode}.csv',index=False)
if __name__=='__main__':
 import sys
 run(int(sys.argv[1]))

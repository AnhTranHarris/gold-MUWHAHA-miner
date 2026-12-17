"""Causal event features, offline labels and preceding-month model fit. Atomic monthly checkpoints."""
import os
os.environ.update(OMP_NUM_THREADS='3',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
import ctypes as C, pathlib, hashlib, sys
import numpy as np, pandas as pd, lightgbm as lgb
D=pathlib.Path(__file__).resolve().parent; R=D.parent; T=pathlib.Path('/tmp/plerci'); V=R/'whatif_v3'; RAW=pathlib.Path('/tmp/whatif_raw');Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);P=C.c_void_p;I=C.c_int
L=C.CDLL(str(T/'events.so'));L.events.argtypes=[P,I,P,P,I,P,P,P];L.labels.argtypes=[P,I,P,P,I,P,P,P,P,P,P,P]
G=C.CDLL('/tmp/early_e07/geometry.so');G.geom.argtypes=[P,I,P,P,I,P,P,P]
PIN={pathlib.Path(p).name:h for h,p in (r.split() for r in (V/'RAW_QUOTES.sha256').read_text().splitlines())}
TH=np.array([-10,-5,-3,-2,-1,-.5,0,.5,1,2,3,5],dtype='f4')
def qload(m):return np.memmap(RAW/f'month{m:02}.bin',dtype=Q,mode='r')
def atomic(p,**kw):
 temp=p.with_suffix('.tmp.npz');np.savez(temp,**kw);temp.replace(p)
def data(m):
 p=T/f'events{m:02}.npz'
 if p.exists():return dict(np.load(p))
 q=qload(m);assert hashlib.file_digest((RAW/f'month{m:02}.bin').open('rb'),'sha256').hexdigest()==PIN[f'month{m:02}.bin'];v=np.load(V/f'execution_{m:02}.npz');f=v['fill_ordinal'];s=v['correct_side'];n=len(f);j=np.full((n,6),-1,'i4');typ=np.full((n,6),-1,'i1');X=np.empty((n,6,36),'f4');L.events(q.ctypes.data,len(q),f.ctypes.data,s.ctypes.data,n,j.ctypes.data,typ.ctypes.data,X.ctypes.data);mask=j>=0;off=np.r_[0,np.cumsum(mask.sum(1))].astype('i4');ids=np.repeat(np.arange(n,dtype='i4'),mask.sum(1));j=j[mask];typ=typ[mask];X=X[mask];g=np.empty((len(j),24),'f4');G.geom(q.ctypes.data,len(q),f.ctypes.data,s.ctypes.data,n,off.ctypes.data,j.ctypes.data,g.ctypes.data);y=np.zeros((len(j),10),'f4');valid=np.zeros(len(j),'u1');outs=[v[f'hft07_hft09_{l}'] for l in [0,250,1000]];L.labels(q.ctypes.data,len(q),f.ctypes.data,s.ctypes.data,n,off.ctypes.data,j.ctypes.data,*[o.ctypes.data for o in outs],y.ctypes.data,valid.ctypes.data);assert np.isfinite(X).all() and np.isfinite(g).all();assert (j>f[ids]).all();assert np.all(np.diff(j)[np.diff(ids)==0]>0);atomic(p,off=off,i=ids,j=j,typ=typ,x=X,geo=g,y=y,valid=valid);print('EVENTS',m,n,len(j),int(valid.sum()),flush=True);return dict(off=off,i=ids,j=j,typ=typ,x=X,geo=g,y=y,valid=valid)
def lgb_fit(x,y,w,objective='regression',rounds=24):
 return lgb.train(dict(objective=objective,verbosity=-1,num_threads=3,learning_rate=.15,num_leaves=31,min_data_in_leaf=180,lambda_l2=4,force_col_wise=True,seed=42,deterministic=True,max_bin=63),lgb.Dataset(x,label=y,weight=w),num_boost_round=rounds)
def fit(m):
 p=T/f'pred{m:02}.npz'
 if p.exists():return
 a=data(m);b=data(m-1);valid=b['valid'].astype(bool);y=b['y'];gain=(y[:,:3]-y[:,3:6]).min(1);benefit=(np.minimum(y[:,:3],0)-np.minimum(y[:,3:6],0)).min(1)
 h=y[:,3:6].min(1);c=y[:,:3].min(1);dist=np.column_stack([y[:,6],y[:,7],y[:,9],gain>0,y[:,8],h,c,(h[:,None]<TH).astype('f4'),(c[:,None]<TH).astype('f4')]).astype('f4')
 pred=np.zeros((len(a['j']),2,2+dist.shape[1]),'f4');qa=[]
 for k in (0,1):
  B=b['x'][:,:20] if k==0 else np.column_stack([b['x'],b['geo']]);A=a['x'][:,:20] if k==0 else np.column_stack([a['x'],a['geo']]);
  for side in (0,1):
   tr=valid&(b['x'][:,16]==side);te=a['x'][:,16]==side;ids=b['i'][tr];w=1/np.bincount(ids)[ids];w*=len(w)/w.sum();X=B[tr];Z=A[te];prefix=f'm{m:02}_d{k}_s{side}'
   for col,target in enumerate([gain,benefit]):
    model=lgb_fit(X,target[tr],w);model.save_model(str(D/f'{prefix}_head{col}.txt'));pred[te,k,col]=model.predict(Z,num_threads=3).astype('f4')
   model=lgb_fit(X,y[tr,6],w,objective='binary',rounds=12);model.save_model(str(D/f'{prefix}_partition.txt'));lt=model.predict(X,pred_leaf=True,num_threads=3);le=model.predict(Z,pred_leaf=True,num_threads=3);dt=dist[tr];mu=np.average(dt,axis=0,weights=w);pr=np.zeros((len(Z),dt.shape[1]),'f4');tabs={}
   for r in range(lt.shape[1]):
    idx=lt[:,r].astype('i4');ix=le[:,r].astype('i4');n=max(idx.max(),ix.max())+1;count=np.bincount(idx,weights=w,minlength=n);tab=np.column_stack([(np.bincount(idx,weights=w*dt[:,z],minlength=n)+20*mu[z])/(count+20) for z in range(dt.shape[1])]).astype('f4');pr+=tab[ix]/lt.shape[1];tabs[str(r)]=tab
   pred[te,k,2:]=pr;np.savez_compressed(D/f'{prefix}_leaf.npz',**tabs);print('FIT',m,k,side,len(X),len(Z),flush=True)
  mask=a['valid'].astype(bool);yy=a['y'][mask];pr=pred[mask,k];dg=(yy[:,:3]-yy[:,3:6]).min(1);bl=(np.minimum(yy[:,:3],0)-np.minimum(yy[:,3:6],0)).min(1);qa.append(dict(month=m,design=k,events=len(a['j']),valid=int(mask.sum()),gain_mae=np.abs(pr[:,0]-dg).mean(),gain_bias=(pr[:,0]-dg).mean(),loss_benefit_mae=np.abs(pr[:,1]-bl).mean(),destructive_brier=((pr[:,2]-yy[:,6])**2).mean(),destructive_observed=yy[:,6].mean(),destructive_predicted=pr[:,2].mean(),cash_positive_gate=int(((pr[:,0]>0)&(pr[:,1]>0)).sum()),eventual_loss_prob_mean=pr[:,4].mean()))
  assert np.all(np.diff(pred[:,k,9:21],axis=1)>=-1e-6) and np.all(np.diff(pred[:,k,21:33],axis=1)>=-1e-6)
 prev=np.load(V/f'execution_{m-1:02}.npz');rate=float(np.mean(prev['hft07_hft09_0'][:,5])/100);atomic(p,off=a['off'],j=a['j'],typ=a['typ'],pred=pred,prior_mean=np.array(rate));pd.DataFrame(qa).to_csv(D/f'cal_{m:02}.csv',index=False);print('FIT_DONE',m,len(a['j']),flush=True)
if __name__=='__main__':
 for m in map(int,sys.argv[1:]):fit(m)

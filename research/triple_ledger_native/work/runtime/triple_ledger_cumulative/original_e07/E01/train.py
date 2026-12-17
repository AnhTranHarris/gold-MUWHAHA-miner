"""Previous-month fitting; observed prefix features only, labels separate."""
import os
os.environ.update(OMP_NUM_THREADS='3',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
import numpy as np,pandas as pd,ctypes as C,hashlib,sys,pathlib,lightgbm as lgb
D=pathlib.Path(__file__).resolve().parent;R=D.parent;TMP=pathlib.Path('/tmp/early_e01');RAW=pathlib.Path('/tmp/whatif_raw');V=R/'whatif_v3';Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);P=C.c_void_p;I=C.c_int
DLL=C.CDLL(str(TMP/'features.so'));DLL.extract.argtypes=[P,I,P,P,I,P,P,P];DLL.extract.restype=I
F=34
PINS={pathlib.Path(p).name:h for h,p in (s.split() for s in (V/'RAW_QUOTES.sha256').read_text().splitlines())}
SOURCE=R/'R9_FEB_SEP_COINEXX_244372_OUTCOME_ALIGNED_MERGE_V1_20261122.zip'
def qload(m):return np.memmap(RAW/f'month{m:02}.bin',dtype=Q,mode='r')
def feat(q,f,s):
 f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');o=np.zeros(len(f)+1,'i4');j=np.empty(len(f)*32,'i4');x=np.empty((len(j),F),'f4');n=DLL.extract(q.ctypes.data,len(q),f.ctypes.data,s.ctypes.data,len(f),o.ctypes.data,j.ctypes.data,x.ctypes.data);assert n<=len(j) and n==o[-1];return o,j[:n].copy(),x[:n].copy()
def extract(m):
 if (TMP/f'target{m:02}.npz').exists() and (m==1 or (TMP/f'source{m:02}.npz').exists()):return
 q=qload(m);assert hashlib.file_digest((RAW/f'month{m:02}.bin').open('rb'),'sha256').hexdigest()==PINS[f'month{m:02}.bin'];z=np.load(V/f'execution_{m:02}.npz');f=z['fill_ordinal'];s=z['correct_side'];o,j,x=feat(q,f,s);i=np.repeat(np.arange(len(f),dtype='i4'),np.diff(o));base=z['hft07_hft09_0'];e=base[:,1];rq=base[:,3];jj=np.minimum(j+1,len(q)-1);valid=(base[i,14]==1)&(e[i]<len(q))&(j+1<=e[i])&(q['t'][j]<rq[i])&(j+1<len(q))&(q['t'][jj]-q['t'][j]<=2000)&(q['t'][jj]-q['t'][f[i]]<30000)&(base[i,6]==0)&(base[i,7]==0);now=np.where(s[i],q['b'][f[i]]-q['a'][jj]-2,q['b'][jj]-q['a'][f[i]]-2)/100.;end=base[i,5]/100.;Y=np.column_stack([now-end,np.minimum(now,0)-np.minimum(end,0),(end>0).astype('f4'),end]).astype('f4');np.savez(TMP/f'target{m:02}.npz',off=o,j=j,x=x,valid=valid,y=Y,i=i);print('TARGET',m,len(f),len(j),valid.sum(),flush=True)
 if m>1:
  sys.path.insert(0,str(R/'early_exit_baseline'));from audit import load
  assert hashlib.file_digest(SOURCE.open('rb'),'sha256').hexdigest()=='335717b740c1ab8684f7d4f73e638f4cd5ca8485587e7107336ec9d462683837'
  d=pd.read_pickle('/tmp/early_source.pkl') if pathlib.Path('/tmp/early_source.pkl').exists() else load();d=d[d.month==m];d=d[d.strict & ~d.overlaps_any_other_mapped_trade.astype(bool) & ~d.borrowed_time_outside_nonoverlap_partition.astype(bool)];f=d.entry_quote_ordinal.to_numpy('i4')-1;s=d.side.eq('SELL').to_numpy('i1');endidx=d.exit_quote_ordinal.to_numpy('i4')-1;assert np.array_equal(q['t'][f],d.entry_time_msc);assert np.array_equal(q['t'][endidx],d.exit_time_msc);end=d.net.to_numpy();assert np.array_equal(np.rint(end*100).astype('i4'),np.where(s,q['b'][f]-q['a'][endidx]-2,q['b'][endidx]-q['a'][f]-2));o,j,x=feat(q,f,s);i=np.repeat(np.arange(len(f),dtype='i4'),np.diff(o));valid=(j+1<=endidx[i]);i=i[valid];j=j[valid];x=x[valid];now=np.where(s[i],q['b'][f[i]]-q['a'][j+1]-2,q['b'][j+1]-q['a'][f[i]]-2)/100.;end=end[i];Y=np.column_stack([now-end,np.minimum(now,0)-np.minimum(end,0),(end>0).astype('f4'),end]).astype('f4');np.savez(TMP/f'source{m:02}.npz',x=x,y=Y,i=i);print('SOURCE',m,len(f),len(j),flush=True)
def fit(x,y,ids,cols,name,m,side):
 weights=1/np.bincount(ids)[ids];weights*=len(weights)/weights.sum();models=[]
 for k in range(3):
  objective='binary' if k==2 else 'regression';yy=y[:,k] if k==2 else np.clip(y[:,k],-10,10)
  d=lgb.Dataset(x[:,cols],label=yy,weight=weights,free_raw_data=True);model=lgb.train(dict(objective=objective,verbosity=-1,num_threads=3,learning_rate=.10,num_leaves=15,min_data_in_leaf=200,lambda_l2=5,force_col_wise=True,seed=19,deterministic=True),d,num_boost_round=35);model.save_model(str(D/f'{name}_{m:02}_{side}_{k}.txt'));models.append(model)
 return models
def train(m):
 if (TMP/f'early{m:02}.npz').exists():return
 a=np.load(TMP/f'target{m:02}.npz');x=a['x'];p1=np.zeros((len(x),3),'f4');p2=p1.copy();p1[:,2]=1;p2[:,2]=1;metrics=[];cols1=list(range(24));cols2=list(range(F));
 if m>=3:
  for name,path,cols,p in [('source',TMP/f'source{m-1:02}.npz',cols1,p1),('transfer',TMP/f'target{m-1:02}.npz',cols2,p2)]:
   z=np.load(path);mask=z['valid'] if 'valid' in z else slice(None);xx=z['x'][mask];yy=z['y'][mask];ii=z['i'][mask]
   for side in [0,1]:
    tr=xx[:,16]==side;te=x[:,16]==side;models=fit(xx[tr],yy[tr],ii[tr],cols,name,m,side);p[te]=np.column_stack([k.predict(x[te][:,cols],num_threads=3) for k in models]);metrics.append(dict(month=m,cycle=name,side=side,train_rows=tr.sum(),prediction_rows=te.sum()))
   del z,xx,yy,ii
 c1=(p1[:,0]>0)&(p1[:,1]>0)&(p1[:,2]<.5);c2=(p2[:,0]>0)&(p2[:,1]>0)&(p2[:,2]<.5);c3=c1&c2
 np.savez(TMP/f'early{m:02}.npz',off=a['off'],j=a['j'],c1=c1.astype('u1'),c2=c2.astype('u1'),c3=c3.astype('u1'),p1=p1,p2=p2)
 pd.DataFrame(metrics,columns=['month','cycle','side','train_rows','prediction_rows']).to_csv(D/f'train_{m:02}.csv',index=False);print('MODELS',m,len(x),int(c1.sum()),int(c2.sum()),int(c3.sum()),flush=True)
if __name__=='__main__':
 for m in map(int,sys.argv[2:]):
  if sys.argv[1]=='extract':extract(m)
  else:train(m)

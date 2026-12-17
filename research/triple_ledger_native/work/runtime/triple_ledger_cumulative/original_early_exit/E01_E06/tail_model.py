"""Widen to forward adverse excursion and recovery time; train on prior frozen V3 outcomes."""
from train import *
T=C.CDLL(str(TMP/'tail.so'));T.tail.argtypes=[P,I,P,P,P,I,P,P,P]
def labels(m):
 path=TMP/f'tail_labels{m:02}.npz'
 if path.exists():return
 q=qload(m);a=np.load(TMP/f'target{m:02}.npz');z=np.load(V/f'execution_{m:02}.npz');f=np.ascontiguousarray(z['fill_ordinal'],'i4');s=np.ascontiguousarray(z['correct_side'],'i1');e=np.ascontiguousarray(z['hft07_hft09_0'][:,1],'i4');o=a['off'];j=a['j'];y=np.full((len(j),2),np.nan,'f4');T.tail(q.ctypes.data,len(q),f.ctypes.data,s.ctypes.data,e.ctypes.data,len(f),o.ctypes.data,j.ctypes.data,y.ctypes.data);assert np.isfinite(y[a['valid']]).all();np.savez(path,y=y);print('TAIL_LABELS',m,a['valid'].sum(),flush=True)
def train_tail(m):
 path=TMP/f'tail_pred{m:02}.npz'
 if path.exists():return
 a=np.load(TMP/f'target{m:02}.npz');x=a['x'];pred=np.zeros((len(x),3),'f4');stats=[]
 if m>=3:
  b=np.load(TMP/f'target{m-1:02}.npz');y=np.load(TMP/f'tail_labels{m-1:02}.npz')['y'];valid=b['valid'];xx=b['x'][valid];yy=y[valid];ids=b['i'][valid];
  for side in [0,1]:
   tr=xx[:,16]==side;te=x[:,16]==side;w=1/np.bincount(ids[tr])[ids[tr]];w*=len(w)/w.sum()
   for k,(objective,label,alpha) in enumerate([('quantile',np.clip(yy[tr,0],0,20),.95),('regression',np.clip(yy[tr,0],0,20),.5),('binary',(yy[tr,1]>=30).astype('f4'),.5)]):
    d=lgb.Dataset(xx[tr],label=label,weight=w);model=lgb.train(dict(objective=objective,alpha=alpha,verbosity=-1,num_threads=3,learning_rate=.10,num_leaves=15,min_data_in_leaf=200,lambda_l2=5,force_col_wise=True,seed=19,deterministic=True),d,num_boost_round=35);model.save_model(str(D/f'tail_{m:02}_{side}_{k}.txt'));pred[te,k]=model.predict(x[te],num_threads=3)
   stats.append(dict(month=m,side=side,train_rows=tr.sum(),pred_rows=te.sum()))
 np.savez(path,pred=pred);pd.DataFrame(stats,columns=['month','side','train_rows','pred_rows']).to_csv(D/f'tail_train_{m:02}.csv',index=False);print('TAIL_MODELS',m,len(x),float(pred[:,0].max()),flush=True)
if __name__=='__main__':
 for m in map(int,sys.argv[2:]):
  if sys.argv[1]=='label':labels(m)
  else:train_tail(m)

"""Prior-only exact market-path teacher. Never treat virtual reference
anchors as observed Actual or use same-month reference outcomes."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='3'
from pathlib import Path
import numpy as np, lightgbm as lgb,json
from temporal_data import tape,temporal,context,geom
D=Path(__file__).resolve().parent;W=D.parent
def direct_labels(c,b):
 q=c[np.arange(len(b)),b,-1,0];a=c[np.arange(len(b)),1-b,-1,0]
 return np.where((q<150)&(a>=150),0,np.where((q>=150)&(q>a),1,np.where((q>=150)&(a>q),2,np.where((q<150)&(a<150),3,4)))).astype('i4')
def xf(geom0,ctx,clock,side):
 x=geom0.copy().reshape(-1,8,9);sg=1-2*side
 x[:,:,0]*=sg[:,None];x[:,:,2]*=sg[:,None];x[:,:,3]=np.where(side[:,None]==0,x[:,:,3],1-x[:,:,3])
 hour=clock/3600000%24
 return np.column_stack([x.reshape(-1,72),np.log1p(ctx[:,1]),np.log1p(ctx[:,2]),sg*ctx[:,3]/ctx[:,2],ctx[:,4],ctx[:,5]/120,np.sin(hour*np.pi/12),np.cos(hour*np.pi/12),side]).astype('f4')
def spaced(t,ms=32000):
 ix=[];last=-10**18
 for i,v in enumerate(t):
  if v>=last+ms:ix.append(i);last=v
 return np.asarray(ix,'i8')
def read(m):
 if m<=4:
  z=np.load(W/'c55_wu04'/f'temporal_m{m:02}.npz');clock=z['clock'];idx=spaced(clock);g=z['geometry'][idx];c=z['context'][idx];cash=z['cash'][idx];clock=clock[idx];source=len(z['clock'])
 else:
  q=tape(5);ticks=q['t'];target=np.arange(ticks[0]+300000,ticks[-1]-32000,32000,dtype='i8');j=np.searchsorted(ticks,target);j=np.unique(j[(j>1)&(j<len(q)-2)])
  # Prevent accidental selection of a quote far beyond the requested clock.
  j=j[spaced(ticks[j])];y,cash,valid=temporal(q,j);j=j[valid];cash=cash[valid];clock=ticks[j-1];g=geom(q,j-1);c=context(q,j-1);source=len(target)
  # Source-exact validity and time spacing; when market closed, searchsorted
  # deduplicates to the next open and temporal teacher excludes large gaps.
  assert (np.diff(ticks[j])>=32000).all()
 y=[];x=[]
 for side in (0,1):
  b=np.full(len(c),side,'i8');x.append(xf(g,c,clock,b));y.append(direct_labels(cash,b))
 rec=dict(month=m,source_paths=int(source),selected_anchors=len(clock),n_oriented=2*len(clock),first_clock=int(clock.min()),last_clock=int(clock.max()),class_counts=np.bincount(np.concatenate(y),minlength=5).tolist())
 print(rec,flush=True)
 return np.concatenate(x),np.concatenate(y),rec
def train():
 X=[];Y=[];recs=[];fit=[]
 for m in range(1,6):
  x,y,r=read(m);X.append(x);Y.append(y);recs.append(r)
  data=lgb.Dataset(np.concatenate(X),label=np.concatenate(Y),free_raw_data=True)
  model=lgb.train(dict(objective='multiclass',num_class=5,learning_rate=.08,num_leaves=15,min_data_in_leaf=160,feature_fraction=.9,lambda_l2=8.,verbosity=-1,num_threads=3,seed=55072,deterministic=True,force_col_wise=True),data,num_boost_round=64)
  model.save_model(str(D/f'reference_risk_m{m+1:02}.txt'))
  fit.append(dict(predict_month=m+1,train_rows=sum(map(len,Y)),latest_train_month=m))
  (D/'reference_risk_receipt.json').write_text(json.dumps(dict(reference=recs,fits=fit,authority_changed=False),indent=2))
  print('fit',fit[-1],flush=True)
if __name__=='__main__':train()

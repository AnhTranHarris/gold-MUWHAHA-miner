import os
os.environ['OMP_NUM_THREADS']='3';os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['MKL_NUM_THREADS']='1'
import numpy as np,pandas as pd,lightgbm as lgb,json, pathlib, gc
from sklearn.metrics import roc_auc_score,brier_score_loss
from prepare import *
P=pathlib.Path(__file__).parent;W=P.parent/'raw';M=P/'models';M.mkdir(exist_ok=True);rng=np.random.default_rng(4301)
# all rows: path indices, masks precomputed without outcome as live feature
meta=[];offset=[0]
for m in range(1,10):
 q,k,y,mp=load(m);t=q['t'][k['ord']-1];f=q['t'][k['ord']];emb=(t%DAY>=120000)&(f%DAY<DAY-32000);good=(y['valid']==1)&(f-t<=2000);d=t//DAY%5
 meta.append(dict(m=m,n=len(k),day=d,eligible=good,emb=emb,decision=t,fill=f));offset.append(offset[-1]+len(k))
NALL=offset[-1];day=np.concatenate([x['day'] for x in meta]);eligible=np.concatenate([x['eligible'] for x in meta]);emb=np.concatenate([x['emb'] for x in meta]);valid=eligible&emb
# retain every valid fit row. Random cap for pooled hazard, not grading.
H=valid&(day==2);F=valid&(day>=3);C=valid&(day==0);D=valid&(day==1)
marks=np.empty((NALL,S),np.float32);observed=np.empty_like(marks);rem=np.empty_like(marks)
for j,m in enumerate(range(1,10)):
 q,k,y,mp=load(m);sl=slice(offset[j],offset[j+1]);marks[sl]=y['s']['mark']/100.;observed[sl]=y['s']['observed']/100.;rem[sl]=y['s']['remaining_best']/100.
# stage feature reads, sequential memory. Only valid rows for fitting; invalid rows still replayed.
def features(j):
 x=np.empty((NALL,33),np.float32)
 for z,m in enumerate(range(1,10)):
  _,_,y,_=load(m);x[offset[z]:offset[z+1]]=y['s']['x'][:,j]
 return x
params=dict(verbosity=-1,num_threads=3,learning_rate=.08,num_leaves=15,min_data_in_leaf=240,feature_fraction=.85,lambda_l2=20.,max_bin=63,seed=43,force_col_wise=True)
def fit(x,y,objective,rounds,weights=None):
 ds=lgb.Dataset(x,label=y,weight=weights,free_raw_data=True);return lgb.train(dict(params,objective=objective),ds,num_boost_round=rounds)
# Probability of a future profitable executable mark when negative; probability of additional 25c when positive.
# Both labels use only offline future outcomes; never feed the labels into decision model.
hx=[];hy=[];hz=[]
hi=np.flatnonzero(H)
for j in range(S-1):
 i=rng.choice(hi,min(14000,len(hi)),replace=False);x=features(j)[i];o=observed[i,j];r=rem[i,j];hx.append(x);hy.append(np.where(o<=.02,r>.02,r>=o+.25).astype(np.int8));hz.append(o<=.02)
hx=np.concatenate(hx);hy=np.concatenate(hy);hz=np.concatenate(hz);haz=[]
for name,mask in [('recovery',hz),('extension',~hz)]:
 model=fit(hx[mask],hy[mask],'binary',50);model.save_model(str(M/f'{name}.txt'));haz.append(model)
del hx,hy,hz;gc.collect();print('hazard trained',int(H.sum()),flush=True)
# Fit backward regression: target is the realized reward of the fitted later stopping rule, not the oracle.
# Utility downside variant explicitly penalizes loss and deep-loss tails, no virtual-ledger modification.
# Two folds of fitting days are cross-fitted at every backward step to reduce reuse bias.
configs={'economic':(0.,0.),'survival':(.35,.25)}
models={};scores={k:np.zeros((NALL,S-1),np.float32) for k in configs};prob=np.zeros((NALL,S-1),np.float32)
fold=[valid&(day==3),valid&(day==4)];ii=[np.flatnonzero(f) for f in fold]
# use bounded target in fitting but not in grading
utility={name:marks-risk*np.maximum(-marks,0)-deep*np.maximum(-marks-2,0) for name,(risk,deep) in configs.items()}
future={name:u[:,-1].copy() for name,u in utility.items()}
for j in range(S-2,-1,-1):
 x=features(j);neg=observed[:,j]<=.02;p=np.empty(NALL,np.float32)
 for b,mask in zip(haz,[neg,~neg]):p[mask]=b.predict(x[mask],num_threads=3)
 prob[:,j]=p;xx=np.column_stack([x,p]);del x
 for name in configs:
  u=utility[name];target=np.clip(future[name]-u[:,j],-10,10);pred=[]
  for f,idx in enumerate(ii):
   if len(idx)>65000:idx=rng.choice(idx,65000,replace=False)
   model=fit(xx[idx],target[idx],'regression',26);model.save_model(str(M/f'{name}_{j}_{f}.txt'));pred.append(model.predict(xx,num_threads=3).astype(np.float32))
  sc=(pred[0]+pred[1])*.5;scores[name][:,j]=sc
  # Cross-fitted realized downstream payoff for fitting rows only
  pcf=sc.copy();pcf[fold[0]]=pred[1][fold[0]];pcf[fold[1]]=pred[0][fold[1]]
  future[name]=np.where(pcf>0,future[name],u[:,j])
 if j%3==0: print('stage',j,'completed',flush=True)
np.savez_compressed(W/'predictions.npz',prob=prob,**scores)
# Diagnostic head grade: all actual LN41 valid paths on diagnostic days, every timer observation.
rows=[]
for j in range(S-1):
 o=observed[:,j];r=rem[:,j];i=[]
 for k,m in enumerate(range(1,10)):
  _,_,_,mp=load(m);i.extend(offset[k]+mp['LN41'])
 i=np.asarray(i);i=i[D[i]]
 for label,mask in [('recovery',o[i]<=.02),('extension',o[i]>.02)]:
  a=i[mask];y=(r[a]>.02) if label=='recovery' else (r[a]>=o[a]+.25);p=prob[a,j]
  rows.append(dict(stage_ms=CLOCK[j],head=label,n=len(a),prevalence=float(y.mean()),auc=float(roc_auc_score(y,p)),brier=float(brier_score_loss(y,p))))
pd.DataFrame(rows).to_csv(P/'hazard_grade.csv',index=False)
(P/'fit_receipt.json').write_text(json.dumps({'paths':NALL,'eligible':int(eligible.sum()),'hazard_fit_paths':int(H.sum()),'value_fit_paths':int(F.sum()),'cal_paths':int(C.sum()),'diag_paths':int(D.sum()),'training_folds':[int(f.sum()) for f in fold],'hazard_rounds':50,'value_rounds':26,'feature_count':33,'stages_ms':CLOCK},indent=2))
print('fit complete',flush=True)

"""Same-corpus development; no ledger state in feature construction."""
import os
os.environ['OMP_NUM_THREADS']='4';os.environ['OPENBLAS_NUM_THREADS']='1'
from prep import *
import pandas as pd,lightgbm as lgb,json
from sklearn.metrics import roc_auc_score
sys.path.insert(0,str(P.parent/'LN30_REMEDIATION'));import research as old
R=P/'results';DAY=old.DAY
cfg=dict(objective='binary',learning_rate=.13,num_leaves=40,min_data_in_leaf=80,max_bin=63,num_threads=4,verbosity=-1,seed=3230,lambda_l2=5,force_col_wise=True)
def basefeat(t,p):return np.column_stack([p,np.log(np.maximum(1e-9,p)),p[:,0]-p[:,1],np.sin(2*np.pi*(t%60000)/60000),np.cos(2*np.pi*(t%60000)/60000),np.sin(2*np.pi*(t%DAY)/DAY),np.cos(2*np.pi*(t%DAY)/DAY)]).astype('f4')
def features(m,mode,t,p,training=False):
 b=basefeat(t,p)
 if mode=='control':return b
 if mode.startswith('posterior'):return np.column_stack([b,np.load(W/f'{"postfit" if training else "postfeat"}{mode[9:]}{m:02}.npy')]).astype('f4')
 z=np.memmap(W/f'features{m:02}.bin','f4','r',shape=(len(t),F));cols=np.arange(F).reshape(-1,2,9)[:,0 if mode=='economic' else 1,:].ravel() if mode!='both' else np.arange(F)
 return np.column_stack([b,z[:,cols]]).astype('f4')
def fit(mode):
 rng=np.random.default_rng(3129);X=[];Y=[];WS=[]
 for m in range(5,10):
  z=np.load(U/f'meta{m:02}.npz');t,p,y,c=[z[k] for k in ('t','base','ys','cal')];pr=np.where(y.any(1),.65,.15);ix=(~c)&(rng.random(len(t))<pr);
  if mode.startswith('posterior'):ix &= (t%DAY>=140000)&(t%DAY<DAY-140000)
  X.append(features(m,mode,t,p,True)[ix]);Y.append(y[ix]);WS.append(1/pr[ix]);
 x=np.concatenate(X);y=np.concatenate(Y);w=np.concatenate(WS);del X,Y,WS
 models=[lgb.train(cfg,lgb.Dataset(x,label=y[:,s],weight=w),num_boost_round=48) for s in range(2)]
 for s,mo in enumerate(models):mo.save_model(str(R/f'{mode}{s}.txt'))
 print('fit',mode,len(x),x.shape[1],flush=True);del x,y,w
 auc=[]
 for m in range(5,10):
  z=np.load(U/f'meta{m:02}.npz');t,p,y,c=[z[k] for k in ('t','base','ys','cal')];x=features(m,mode,t,p);v=np.column_stack([mo.predict(x,num_threads=4) for mo in models]).astype('f4');np.save(W/f'{mode}{m:02}.npy',v);auc.append(dict(mode=mode,month=m,buy=roc_auc_score(y[c,0],v[c,0]),sell=roc_auc_score(y[c,1],v[c,1])));print('score',mode,m,flush=True)
 pd.DataFrame(auc).to_csv(R/f'{mode}_auc.csv',index=False)
def evalm(modes):
 A=[];rows=[]
 for m in range(5,10):
  z=np.load(U/f'meta{m:02}.npz');t,f,p,y,c=[z[k] for k in ('t','f','base','ys','cal')];a=old.ref(m);d={k:np.load(W/f'{k}{m:02}.npy') for k in modes};d['base']=p;A.append((m,t,f,c,a,d))
 scales={k:np.quantile(np.concatenate([d[k][c].ravel() for _,_,_,c,_,d in A]),.99) for k in A[0][-1]};cap=sum((a[:,2]//DAY%5==0).sum() for _,_,_,_,a,_ in A)
 for mode in ['base']+modes:
  for mix in ([1.] if mode in ('base','control') else [.25,.5,1.]):
   vs=[(1-mix)*d['base']/scales['base']+mix*d[mode]/scales[mode] for _,_,_,_,_,d in A];lo=0.;hi=max(v.max() for v in vs)
   for _ in range(22):
    th=(lo+hi)/2;n=sum(len(old.admit(t[c],v[c].max(1),th,1500)) for (_,t,f,c,a,d),v in zip(A,vs));lo,hi=(th,hi) if n>cap else (lo,th)
   for (m,t,f,c,a,d),v in zip(A,vs):
    j=old.admit(t,v.max(1),hi,1500);s=np.where(v[:,0]>=v[:,1],1,-1).astype('i1');jc=old.admit(t[c],v[c].max(1),hi,1500);ac=a[a[:,2]//DAY%5==0];mp=old.match(f[j],s[j],a);mc=old.match(f[c][jc],s[c][jc],ac);rows.append(dict(mode=mode,mix=mix,month=m,threshold=hi,proposals=len(j),correct=int((mp>=0).sum()),cal_proposals=len(jc),cal_correct=int((mc>=0).sum())))
    if mix==1.:pd.DataFrame(dict(decision_time_msc=t[j],fill_time_msc=f[j],side=s[j],score=v[j].max(1),target_id=np.where(mp>=0,a[np.maximum(mp,0),0],-1))).to_csv(R/f'{mode}_proposals{m:02}.csv.gz',index=False,compression='gzip')
 df=pd.DataFrame(rows);df.to_csv(R/'ablation.csv',index=False);g=df.groupby(['mode','mix'])[['proposals','correct','cal_proposals','cal_correct']].sum();print(g.to_string(),flush=True);(R/'calibration.json').write_text(json.dumps(dict(scales={k:float(v) for k,v in scales.items()},reference=int(cap))))
if __name__=='__main__':
 if sys.argv[1]=='fit':fit(sys.argv[2])
 else:evalm(sys.argv[2:])

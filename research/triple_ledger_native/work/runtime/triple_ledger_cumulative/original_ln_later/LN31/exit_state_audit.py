"""Offline reference-state information audit ONLY. Never export teacher models or decisions."""
from study import *
exec((P/'state_gap.py').read_text().split('A=[];rng=')[0])
A=[];X={k:[] for k in ('entry_teacher','entry_exit_teacher')};Y=[];WW=[];rng=np.random.default_rng(3129)
for m in range(5,10):
 z=np.load(W/f'meta{m:02}.npz');a=old.ref(m);t,f,c,p,y=[z[k] for k in ('t','f','cal','base','ys')];q=np.memmap(Q/f'month{m:02}.bin',dtype=DT,mode='r');base=np.column_stack([p,np.log(np.maximum(1e-9,p)),p[:,0]-p[:,1],np.sin(2*np.pi*(t%60000)/60000),np.cos(2*np.pi*(t%60000)/60000),np.sin(2*np.pi*(t%DAY)/DAY),np.cos(2*np.pi*(t%DAY)/DAY)]).astype('f4');teacher=feat(t,f,p,q,a[:,2],a[:,4]);xx=np.column_stack([base,teacher]);idx=np.searchsorted(a[:,2],t-2000,side='right')-1;k=np.maximum(0,idx);valid=idx>=0;closed=valid&(a[k,3]<=t);elapsed=np.where(closed,np.minimum(t-a[k,3],300000),0);hold=np.where(closed,np.minimum(a[k,3]-a[k,2],300000),0);ord_exit=np.searchsorted(q['t'],a[k,3],side='left');ord_exit=np.minimum(ord_exit,len(q)-1);ord_entry=a[k,1]-1;mark=np.where(a[k,4]>0,q['b'][ord_exit]-q['a'][ord_entry],q['b'][ord_entry]-q['a'][ord_exit]);mark=np.where(closed,mark,0);# only observable completed exit values enter this diagnostic
 # Active earlier entries/known exits, restricting all state to entries <=t-2s. For chronological history with rare overlaps, calculate count by checking most recent 10 prior entries.
 active=np.zeros(len(t),dtype='f4')
 for j in range(10):
  k0=np.maximum(0,idx-j);active+=((idx>=j)&(a[k0,3]>t))
 ex=np.column_stack([closed,valid&~closed,np.log1p(elapsed),np.log1p(hold),np.clip(mark,-2000,2000),active]).astype('f4');D={'entry_teacher':xx,'entry_exit_teacher':np.column_stack([xx,ex])};prob=np.where(y.any(1),.65,.15);ix=(~c)&(rng.random(len(t))<prob)
 for k,v in D.items():X[k].append(v[ix])
 Y.append(y[ix]);WW.append(1/prob[ix]);A.append((m,t,f,c,a,y,D));print('exit diagnostic input',m,int(ix.sum()),flush=True)
y=np.concatenate(Y);w=np.concatenate(WW);cfg=dict(objective='binary',learning_rate=.13,num_leaves=40,min_data_in_leaf=80,max_bin=63,num_threads=4,verbosity=-1,seed=3130,lambda_l2=5,force_col_wise=True);models={}
for k,v in X.items():
 x=np.concatenate(v);models[k]=[lgb.train(cfg,lgb.Dataset(x,label=y[:,s],weight=w),num_boost_round=48) for s in range(2)];print('fit diagnostic',k,len(x),flush=True)
from sklearn.metrics import roc_auc_score
V=[];au=[]
for m,t,f,c,a,y,D in A:
 preds={k:np.column_stack([mo.predict(D[k],num_threads=4) for mo in model]).astype('f4') for k,model in models.items()};V.append((m,t,f,c,a,preds))
 for k,v in preds.items():au.append(dict(month=m,mode=k,auc_buy=roc_auc_score(y[c,0],v[c,0]),auc_sell=roc_auc_score(y[c,1],v[c,1])))
pd.DataFrame(au).to_csv(R/'exit_teacher_auc.csv',index=False);rows=[];cap=sum((a[:,2]//DAY%5==0).sum() for _,_,_,_,a,_ in V)
for k in V[0][-1]:
 lo=0.;hi=1.
 for _ in range(24):
  th=(lo+hi)/2;n=sum(len(old.admit(t[c],p[k][c].max(1),th,1500)) for _,t,f,c,a,p in V);lo,hi=(th,hi) if n>cap else (lo,th)
 for m,t,f,c,a,p in V:
  v=p[k];j=old.admit(t,v.max(1),hi,1500);s=np.where(v[:,0]>=v[:,1],1,-1).astype('i1');jc=old.admit(t[c],v[c].max(1),hi,1500);ac=a[a[:,2]//DAY%5==0];mp=old.match(f[j],s[j],a);
  mc=old.match(f[c][jc],s[c][jc],ac);rows.append(dict(month=m,mode=k,threshold=hi,proposals=len(j),correct=int((mp>=0).sum()),cal_proposals=len(jc),cal_correct=int((mc>=0).sum())))
df=pd.DataFrame(rows);df.to_csv(R/'exit_teacher_ablation.csv',index=False);print(df.groupby('mode')[['proposals','correct','cal_proposals','cal_correct']].sum().to_string(),flush=True)

"""Teacher-forced state diagnostic only. Offline source-history state is forbidden at live inference."""
from study import *
R=P/'results';W=P/'work'
def feat(t,f,base,q,history,side):
 # State events at least 2s earlier than decision; excludes the current ±1s reference target.
 idx=np.searchsorted(history,t-2000,side='right')-1;valid=idx>=0;k=np.maximum(0,idx);k2=np.maximum(0,idx-1);age=np.where(valid,t-history[k],300000);age=np.minimum(age,300000);prev=np.where(valid&(age<300000),side[k],0);prev2=np.where((idx>0)&(age<300000),side[k2],0)
 qq=np.searchsorted(q['t'],t,side='right')-1;hh=np.searchsorted(q['t'],history[k],side='left');hh=np.minimum(hh,len(q)-1);b=q['b'][qq];ask=q['a'][qq];price=np.where(side[k]>0,q['a'][hh],q['b'][hh]);mtm=np.where(prev>0,b-price,np.where(prev<0,price-ask,0));gap=np.where(idx>0,history[k]-history[k2],300000);gap=np.minimum(gap,300000)
 z=np.column_stack([np.log1p(age),prev,prev2,np.log1p(gap),np.clip(mtm,-1000,1000),np.clip((b+ask-q['b'][hh]-q['a'][hh])*.5,-1000,1000)*valid,((t//60000)==(history[k]//60000))*valid,((history[k]//60000)==(history[k2]//60000))*(idx>0)]).astype('f4')
 z[~valid]=0
 return z
A=[];rng=np.random.default_rng(3129);X={k:[] for k in ('control','teacher','autonomous')};Y=[];WW=[]
for m in range(5,10):
 z=np.load(W/f'meta{m:02}.npz');a=old.ref(m);t,f,c,p,y=[z[k] for k in ('t','f','cal','base','ys')];q=np.memmap(Q/f'month{m:02}.bin',dtype=DT,mode='r');j=old.admit(t,p.max(1),.0884649157524108,1500);ds=np.where(p[j,0]>=p[j,1],1,-1);xx=np.column_stack([p,np.log(np.maximum(1e-9,p)),p[:,0]-p[:,1],np.sin(2*np.pi*(t%60000)/60000),np.cos(2*np.pi*(t%60000)/60000),np.sin(2*np.pi*(t%DAY)/DAY),np.cos(2*np.pi*(t%DAY)/DAY)]).astype('f4')
 teacher=feat(t,f,p,q,a[:,2],a[:,4]);auto=feat(t,f,p,q,f[j],ds);D={'control':xx,'teacher':np.column_stack([xx,teacher]),'autonomous':np.column_stack([xx,auto])};prob=np.where(y.any(1),.65,.15);ix=(~c)&(rng.random(len(t))<prob)
 for k,v in D.items():X[k].append(v[ix])
 Y.append(y[ix]);WW.append(1/prob[ix]);A.append((m,t,f,c,p,y,a,D));print('state input',m,ix.sum(),flush=True)
y=np.concatenate(Y);w=np.concatenate(WW);cfg=dict(objective='binary',learning_rate=.13,num_leaves=40,min_data_in_leaf=80,max_bin=63,num_threads=3,verbosity=-1,seed=3130,lambda_l2=5,force_col_wise=True);models={}
for k,v in X.items():
 x=np.concatenate(v);models[k]=[lgb.train(cfg,lgb.Dataset(x,label=y[:,s],weight=w),num_boost_round=48) for s in range(2)];
 # Teacher fitted artifacts deliberately not saved as executable models.
 if k!='teacher':
  for s,model in enumerate(models[k]):model.save_model(str(R/f'state_{k}{s}.txt'))
 print('state fitted',k,len(x),flush=True)
del X,Y,WW
from sklearn.metrics import roc_auc_score
au=[];V=[]
for m,t,f,c,p,y,a,D in A:
 preds={k:np.column_stack([mo.predict(D[k],num_threads=3) for mo in model]).astype('f4') for k,model in models.items()};preds['teacher_on_auto']=np.column_stack([mo.predict(D['autonomous'],num_threads=3) for mo in models['teacher']]).astype('f4');preds['unrestricted']=p
 for k,v in preds.items():au.append(dict(month=m,mode=k,auc_buy=roc_auc_score(y[c,0],v[c,0]),auc_sell=roc_auc_score(y[c,1],v[c,1])))
 V.append((m,t,f,c,a,preds))
pd.DataFrame(au).to_csv(R/'state_auc.csv',index=False);rows=[];cap=sum((a[:,2]//DAY%5==0).sum() for _,_,_,_,a,_ in V)
for k in V[0][-1]:
 lo=0.;hi=1.
 for _ in range(24):
  th=(lo+hi)/2;n=sum(len(old.admit(t[c],p[k][c].max(1),th,1500)) for _,t,f,c,a,p in V);lo,hi=(th,hi) if n>cap else (lo,th)
 for m,t,f,c,a,p in V:
  v=p[k];j=old.admit(t,v.max(1),hi,1500);s=np.where(v[:,0]>=v[:,1],1,-1).astype('i1');jc=old.admit(t[c],v[c].max(1),hi,1500);ac=a[a[:,2]//DAY%5==0];mp=old.match(f[j],s[j],a);mc=old.match(f[c][jc],s[c][jc],ac);rows.append(dict(month=m,mode=k,threshold=hi,proposals=len(j),correct=int((mp>=0).sum()),cal_proposals=len(jc),cal_correct=int((mc>=0).sum())))
  if k in ('control','autonomous'):pd.DataFrame(dict(decision_time_msc=t[j],fill_time_msc=f[j],side=s[j],score=v[j].max(1),target_id=np.where(mp>=0,a[np.maximum(mp,0),0],-1))).to_csv(R/f'state_{k}_proposals{m:02}.csv.gz',index=False,compression='gzip')
df=pd.DataFrame(rows);df.to_csv(R/'state_ablation.csv',index=False);print(df.groupby('mode')[['proposals','correct','cal_proposals','cal_correct']].sum().to_string(),flush=True)

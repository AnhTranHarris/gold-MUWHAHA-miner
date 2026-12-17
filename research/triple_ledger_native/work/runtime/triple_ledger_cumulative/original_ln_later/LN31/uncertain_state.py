"""Past-only competing prior-event hypotheses, never use ledger history in inference."""
from study import *
import numba as nb
@nb.njit(cache=True)
def window(t,score,lo,hi):
 # Monotonic maximum deque over interval [t-hi,t-lo], both bounds in past.
 out=np.full(len(t),-1,np.int32);dq=np.empty(len(t),np.int32);h=0;tail=0;j=0
 for i in range(len(t)):
  while j<i and t[j]<=t[i]-lo:
   while tail>h and score[dq[tail-1]]<=score[j]:tail-=1
   dq[tail]=j;tail+=1;j+=1
  while h<tail and t[dq[h]]<t[i]-hi:h+=1
  if h<tail:out[i]=dq[h]
 return out

def features(t,p,bid,ask):
 parts=[]
 for lo,hi in ((2000,10000),(10000,25000),(25000,50000),(50000,120000),(120000,240000)):
  side=[]
  for s in range(2):
   ix=window(t,p[:,s],lo,hi);k=np.maximum(0,ix);valid=ix>=0;prob=p[k,s]*valid;other=p[k,1-s]*valid;age=np.where(valid,t-t[k],hi+1000);mark=(bid-ask[k] if s==0 else bid[k]-ask)*valid;ret=(bid+ask-bid[k]-ask[k])*.5*valid
   side.append(prob);parts.extend((prob,other,np.log1p(age),np.clip(mark,-2000,2000),np.clip(ret,-2000,2000),valid.astype('f4')))
  parts.append((side[0]-side[1])/(1e-8+side[0]+side[1]))
 return np.column_stack(parts).astype('f4')
A=[];rng=np.random.default_rng(3129);xx=[];yy=[];ww=[]
for m in range(5,10):
 z=np.load(W/f'meta{m:02}.npz');a=old.ref(m);t,f,c,p,y=[z[k] for k in ('t','f','cal','base','ys')];q=np.memmap(Q/f'month{m:02}.bin',dtype=DT,mode='r');qi=np.searchsorted(q['t'],t,side='right')-1;bid=q['b'][qi];ask=q['a'][qi];base=np.column_stack([p,np.log(np.maximum(1e-9,p)),p[:,0]-p[:,1],np.sin(2*np.pi*(t%60000)/60000),np.cos(2*np.pi*(t%60000)/60000),np.sin(2*np.pi*(t%DAY)/DAY),np.cos(2*np.pi*(t%DAY)/DAY)]).astype('f4');state=features(t,p,bid,ask);x=np.column_stack([base,state]);pr=np.where(y.any(1),.65,.15);ix=(~c)&(rng.random(len(t))<pr);xx.append(x[ix]);yy.append(y[ix]);ww.append(1/pr[ix]);A.append((m,t,f,c,p,y,a,x));print('uncertain state features',m,len(t),x.shape[1],flush=True)
x=np.concatenate(xx);y=np.concatenate(yy);w=np.concatenate(ww);del xx,yy,ww;cfg=dict(objective='binary',learning_rate=.13,num_leaves=40,min_data_in_leaf=80,max_bin=63,num_threads=3,verbosity=-1,seed=3130,lambda_l2=5,force_col_wise=True);models=[lgb.train(cfg,lgb.Dataset(x,label=y[:,s],weight=w),num_boost_round=48) for s in range(2)];
for s,mo in enumerate(models):mo.save_model(str(R/f'uncertain{s}.txt'))
print('uncertain fitted',len(x),x.shape[1],flush=True);del x,y,w
from sklearn.metrics import roc_auc_score
V=[];auc=[]
for m,t,f,c,p,y,a,x in A:
 v=np.column_stack([mo.predict(x,num_threads=3) for mo in models]).astype('f4');auc.append(dict(month=m,auc_buy=roc_auc_score(y[c,0],v[c,0]),auc_sell=roc_auc_score(y[c,1],v[c,1])));V.append((m,t,f,c,a,p,v))
pd.DataFrame(auc).to_csv(R/'uncertain_auc.csv',index=False);cap=sum((a[:,2]//DAY%5==0).sum() for _,_,_,_,a,_,_ in V);rows=[]
# Compare direct inference and small score blend on same common pool; one pooled calibration threshold.
qb=np.quantile(np.concatenate([p[c].ravel() for _,_,_,c,_,p,v in V]),.99);qu=np.quantile(np.concatenate([v[c].ravel() for _,_,_,c,_,p,v in V]),.99)
for weight in (0.,.25,.5,1.):
 vv=[(1-weight)*p/qb+weight*v/qu for _,_,_,_,_,p,v in V];lo=0.;hi=max(z.max() for z in vv)
 for _ in range(20):
  th=(lo+hi)/2;n=sum(len(old.admit(t[c],z[c].max(1),th,1500)) for (_,t,f,c,a,p,v),z in zip(V,vv));lo,hi=(th,hi) if n>cap else (lo,th)
 for (m,t,f,c,a,p,v),z in zip(V,vv):
  j=old.admit(t,z.max(1),hi,1500);s=np.where(z[:,0]>=z[:,1],1,-1).astype('i1');jc=old.admit(t[c],z[c].max(1),hi,1500);ac=a[a[:,2]//DAY%5==0];mp=old.match(f[j],s[j],a);mc=old.match(f[c][jc],s[c][jc],ac);rows.append(dict(weight=weight,month=m,threshold=hi,proposals=len(j),correct=int((mp>=0).sum()),cal_proposals=len(jc),cal_correct=int((mc>=0).sum())))
df=pd.DataFrame(rows);df.to_csv(R/'uncertain_ablation.csv',index=False);g=df.groupby('weight')[['proposals','correct','cal_proposals','cal_correct']].sum();print(g.to_string(),flush=True);best=float(g.cal_correct.idxmax());th=float(df[df.weight==best].threshold.iloc[0]);(R/'uncertain_selected.json').write_text(json.dumps(dict(weight=best,threshold=th,base_scale=float(qb),state_scale=float(qu),**{k:int(v) for k,v in g.loc[best].items()})))
for m,t,f,c,a,p,v in V:
 z=(1-best)*p/qb+best*v/qu;j=old.admit(t,z.max(1),th,1500);s=np.where(z[:,0]>=z[:,1],1,-1).astype('i1');mp=old.match(f[j],s[j],a);pd.DataFrame(dict(decision_time_msc=t[j],fill_time_msc=f[j],side=s[j],score=z[j].max(1),target_id=np.where(mp>=0,a[np.maximum(mp,0),0],-1))).to_csv(R/f'uncertain_proposals{m:02}.csv.gz',index=False,compression='gzip')
# Prefix state check independent of model scoring.
t=V[0][1];p=V[0][-2];q=np.memmap(Q/'month05.bin',dtype=DT,mode='r');i=np.searchsorted(q['t'],t,side='right')-1;b=q['b'][i];ask=q['a'][i];k=20000;a0=features(t[:k],p[:k],b[:k],ask[:k]);a1=features(t[:k+10000],p[:k+10000],b[:k+10000],ask[:k+10000]);pp=p[:k+10000].copy();pp[k:]=.99;a2=features(t[:k+10000],pp,b[:k+10000],ask[:k+10000]);assert np.array_equal(a0,a1[:k]) and np.array_equal(a0,a2[:k]);(R/'uncertain_prefix.json').write_text(json.dumps(dict(rows=k,exact=True)))

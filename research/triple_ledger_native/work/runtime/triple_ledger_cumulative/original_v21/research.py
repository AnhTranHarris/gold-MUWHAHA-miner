import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='2'
import sys, pathlib, numpy as np, pandas as pd, joblib
from sklearn.cluster import MiniBatchKMeans
from sklearn.ensemble import ExtraTreesRegressor
import importlib.util
spec=importlib.util.spec_from_file_location('v20helper','/mnt/data/AOVL30_v20/research.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
load,route,offer,metrics,correction,correct=(helper.load,helper.route,helper.offer,helper.metrics,helper.correction,helper.correct)
# Import above is pinned v20 helper. This module's own output root is separate.
O=pathlib.Path(__file__).resolve().parent; T=pathlib.Path('/tmp/aovl21'); P=pathlib.Path('/tmp/aovl17'); A=pathlib.Path('/tmp/aovl18'); V20=pathlib.Path('/mnt/data/AOVL30_v20')
# Complete paired future trajectory stays together in each conditional empirical distribution.
# Outputs: 0..11 six horizon win CDF for BUY/SELL; 12..15 >20c/>100c;
# 16..17 clipped mean cash dollars; 18..21 neither/BUY only/SELL only/both;
# 22..23 superiority; 24..25 first passage <=3s; 26..27 expected adverse exposure;
# 28..29 capped signed payoff (for cost robustness); 30..31 expected positive quote fraction.
def payload(y):
 b=y[:,5];s=y[:,17];a=b>0;c=s>0
 return np.column_stack([y[:,:6]>0,y[:,12:18]>0,b>20,b>100,s>20,s>100,np.clip(b/100,-8,15),np.clip(s/100,-8,15),~a&~c,a&~c,~a&c,a&c,b>s,s>b,y[:,6]<=3000/31000,y[:,18]<=3000/31000,np.clip(y[:,9]/100,-15,0),np.clip(y[:,21]/100,-15,0),np.clip((b-20)/100,-8,15),np.clip((s-20)/100,-8,15),y[:,10],y[:,22]]).astype('f4')
# In each tree leaf estimate empirical outcome distribution using an honest disjoint reference set.
def fit_forest(x,y,z,side,seed):
 rng=np.random.default_rng(seed);i=rng.permutation(len(x));a=i[:len(i)//2];b=i[len(i)//2:];target=np.column_stack([np.arcsinh(y[:,12*side:12*side+6]/100),y[:,12*side+6],np.arcsinh(y[:,12*side+9]/100)]).astype('f4')
 model=ExtraTreesRegressor(n_estimators=8,max_depth=9,min_samples_leaf=90,max_features=.55,n_jobs=2,random_state=seed);model.fit(x[a],target[a]);tables=[];global_mean=z[b].mean(0)
 for t in model.estimators_:
  leaf=t.apply(x[b]);n=np.bincount(leaf,minlength=t.tree_.node_count);s=np.zeros((len(n),z.shape[1]),'f4');np.add.at(s,leaf,z[b]);tables.append(((s+12*global_mean)/(n[:,None]+12)).astype('f4'))
 return model,tables

def forest_pred(x,obj):
 model,tables=obj;out=np.zeros((len(x),tables[0].shape[1]),'f4')
 for t,tab in zip(model.estimators_,tables):out+=tab[t.apply(x)]
 return out/len(tables)

# A separate nonparametric trajectory ensemble: soft assignment to four historical state prototypes.
def fit_mix(x,z,seed,n=96):
 mu=x.mean(0);sd=np.maximum(x.std(0),.04);u=np.clip((x-mu)/sd,-5,5);km=MiniBatchKMeans(n_clusters=n,batch_size=2048,n_init=1,max_iter=30,random_state=seed);lab=km.fit_predict(u);cent=km.cluster_centers_.astype('f4');cnt=np.bincount(lab,minlength=n);s=np.zeros((n,z.shape[1]),'f4');np.add.at(s,lab,z);means=((s+20*z.mean(0))/(cnt[:,None]+20)).astype('f4');return mu,sd,cent,means

def mix_pred(x,obj):
 mu,sd,c,tab=obj;u=np.clip((x-mu)/sd,-5,5);dist=(u*u).sum(1)[:,None]+(c*c).sum(1)-2*u@c.T;ind=np.argpartition(dist,3,axis=1)[:,:4];d=np.take_along_axis(dist,ind,axis=1);w=np.exp(-(d-d.min(1)[:,None])/max(2,x.shape[1]*.12));w/=w.sum(1)[:,None];return (tab[ind]*w[:,:,None]).sum(1)

def side_score(z,s):
 return z[:,5+6*s]+.16*z[:,16+s]+.22*z[:,19+s]+.15*z[:,22+s]+.08*z[:,12+2*s] + .04*z[:,24+s]

def forecast_metrics(pred,truth):
 # probabilities from empirical distributions, with common four-category probabilities
 return np.square(pred[:,:12]-truth[:,:12]).sum(dtype='f8'),np.square(pred[:,18:22]-truth[:,18:22]).sum(dtype='f8'),float(-np.sum(truth[:,18:22]*np.log(np.maximum(pred[:,18:22],1e-8)),dtype='f8'))

def features(m,n):
 h=np.memmap(T/f'm{m}.x','f4','r',shape=(n,60));reg=np.memmap(P/f'm{m}.reg','f4','r',shape=(n,84));morph=np.memmap(A/f'm{m}.x','f4','r',shape=(n,96));return h,reg,morph
# Different side-specific features: common conditional timing, side-specific ordered Bid/Ask paths and HTF location.
def xget(fs,i):
 h,reg,morph=fs
 return np.column_stack([h[i],reg[i][:,np.r_[0:14,28:42,56:70]],morph[i][:,np.r_[0:32,64:96]]]).astype('f4')
BUY=np.r_[0:102,102+np.array([i for i in range(64) if i%4!=0])];SELL=np.r_[0:102,102+np.array([i for i in range(64) if i%4!=1])];DUR=np.arange(60);JOINT=np.arange(166)

def main(m):
 r,p,q=load(m);n=len(r);f=r['f'];d0=f-1;assert np.array_equal(r['dt'],q['t'][d0]);v=r['valid']>0;Y=r['y'];labels=np.memmap(A/f'm{m}.y','f4','r',shape=(n,24));assert np.array_equal(labels[v][:,[5,17]],Y[v]);fs=features(m,n);h=fs[0];j=np.flatnonzero((p>=0).any(1));eligible=(q['t'][f]-q['t'][d0]<=2000);good=v&eligible&(r['t']<q['t'][-1]-35000);rng=np.random.default_rng(21000+m);allgood=np.flatnonzero(good);parents=j[good[j]];ix=np.unique(np.r_[rng.choice(allgood,min(28000,len(allgood)),False),rng.choice(parents,min(18000,len(parents)),False)]);trainx=xget(fs,ix);trainy=np.array(labels[ix]);np.savez_compressed(O/f'train{m}.npz',x=trainx,y=trainy,p=p[ix],f=f[ix]);
 # prequential next-event joint duration/mark verification over all candidates
 dt=q['t'][f]-q['t'][d0];db=q['b'][f]-q['b'][d0];da=q['a'][f]-q['a'][d0];bb=np.select([dt==0,dt<=25,dt<=100,dt<=250,dt<=1000],[0,1,2,3,4],5);target=bb*3+np.sign(db+da)+1;ii=np.arange(n);rec=[]
 for k,name in [(0,'global'),(18,'context')]:
  pr=h[ii,k+target];rec.append(dict(month=m,model=name,n=n,logloss=float(-np.log(np.maximum(pr,1e-9)).sum(dtype='f8')/n),duration_brier=float(np.square(h[:,k:k+18].reshape(-1,6,3).sum(2)-np.eye(6,dtype='f4')[bb]).sum(dtype='f8')/n)))
 pd.DataFrame(rec).to_csv(O/f'duration_{m}.csv',index=False)
 sc=np.zeros((len(j),4,2),'f4');full=np.zeros((n,2),'f4');fullwin=np.zeros((n,2),'f4');diag=np.zeros((4,3),'f8');ng=0;models=None
 if m>=2:
  hist=[dict(np.load(O/f'train{k}.npz')) for k in range(max(1,m-2),m)];x=np.concatenate([z['x'] for z in hist]);y=np.concatenate([z['y'] for z in hist]);z=payload(y);models=[fit_mix(x[:,DUR],z,21100+m,64),fit_mix(x[:,JOINT],z,21200+m,96),fit_forest(x[:,BUY],y,z,0,21300+m),fit_forest(x[:,SELL],y,z,1,21400+m)];joblib.dump(models,O/f'model{m}.joblib',compress=3)
  for lo in range(0,n,30000):
   hi=min(n,lo+30000);k=slice(lo,hi);a=xget(fs,k);pr=[mix_pred(a[:,DUR],models[0]),mix_pred(a[:,JOINT],models[1]),forest_pred(a[:,BUY],models[2]),forest_pred(a[:,SELL],models[3])];ind=np.flatnonzero(v[k]);ng+=len(ind);truth=payload(labels[k][ind]);
   for l in range(4):diag[l]+=forecast_metrics(pr[l][ind],truth)
   # R137 duration only, R140 joint latent trajectory mixture, R138/139 independent conditional forest, R141 cooperation.
   sco=np.stack([np.column_stack([side_score(pr[l],0),side_score(pr[l],1)]) for l in (0,1)],axis=1);side=np.column_stack([side_score(pr[2],0),side_score(pr[3],1)]);co=.5*sco[:,1]+.5*side;allscore=np.concatenate([sco,side[:,None,:],co[:,None,:]],axis=1);a0=np.searchsorted(j,lo);a1=np.searchsorted(j,hi);sc[a0:a1]=allscore[j[a0:a1]-lo];full[k]=co;fullwin[k]=np.column_stack([.5*(pr[1][:,5]+pr[2][:,5]),.5*(pr[1][:,11]+pr[3][:,11])]);
  pd.DataFrame([dict(month=m,model=nm,n=ng,horizon_brier=diag[k,0]/(ng*12),joint_brier=diag[k,1]/ng,joint_logloss=diag[k,2]/ng) for k,nm in enumerate(['duration','joint_mixture','buy_forest','sell_forest'])]).to_csv(O/f'forecast_{m}.csv',index=False)
 # preserve bounded training samples and previous forecasts, not giant caches
 prev=dict(np.load(O/f'pred{m-1}.npz')) if m>=2 else None;d=np.tile(d0,(3,1));el=np.zeros((3,n),'u1');el[0]=eligible;y3=np.tile(Y[None,:,:],(3,1,1));v3=np.tile(v,(3,1));rows=[];cal=[];save={};prior=np.load(V20/f'decisions{m}.npz');
 for mode in range(2):
  par=p[:,mode];pj=par[j];variants={'parent':par.copy()};old=par.copy();key=f'{mode}_R131_joint';old[prior[key+'_i']]=prior[key+'_s'];assert np.array_equal(old>=0,par>=0);variants['R131']=old
  for col,name in enumerate(['R137_duration','R140_joint','R138_139_forest','R141_cooperative']):
   th=correction(prev['p'][:,mode],prev['y'],prev['v'],prev['sc'][:,col]) if m>=3 else [np.inf]*2;c=par.copy();c[j]=correct(pj,sc[:,col],th);variants[name]=c;cal.append(dict(month=m,schedule=mode,model=name,buy=th[0],sell=th[1]))
  # isolate independent destination sides
  c=variants['R138_139_forest'];variants['R138_buy']=np.where((par==1)&(c==0),0,par).astype('i1');variants['R139_sell']=np.where((par==0)&(c==1),1,par).astype('i1');variants['R141_agree']=np.where((variants['R140_joint']==c)&(c!=par),c,par).astype('i1');variants['R141_unrestricted']=np.where(par>=0,0,par).astype('i1');variants['R141_unrestricted'][j]=np.where(pj>=0,sc[:,3].argmax(1),-1) if m>=2 else pj
  for name,c in variants.items():
   out,st=route(q,d,el,offer(c));assert np.array_equal(out>=0,par>=0);rows.append(metrics(r,par,q,d,y3,v3,out,st,mode,name,m));key=f'{mode}_{name}';save[key]=out[j]
  # full population competing proposals: previous-month calibration, frozen threshold.
  # preserve parent priority when a new offer coincides; capacity competition still occurs chronologically.
  threshold=np.inf;best=(0,0)
  if m>=3:
   pr=prev['new_stats'][mode]; # independently computed preceding-month trade, win and net deltas on predeclared quantile grid
   for k,(dn,dw,dc,dtot) in enumerate(pr):
    if dn>=0 and dc>=0 and dw>=0 and dtot>=0 and (dw,dc)>best:best=(dw,dc);threshold=float(prev['thresholds'][mode,k])
  side=full.argmax(1).astype('i1');quality=full.max(1);cand=(par<0)&(quality>threshold)&eligible;off=par.copy();off[cand]=side[cand];out,st=route(q,d,el,offer(off));rows.append(metrics(r,par,q,d,y3,v3,out,st,mode,'R141_full_compete',m));save[f'{mode}_R141_full_compete_i']=np.flatnonzero(out>=0).astype('i4');save[f'{mode}_R141_full_compete_s']=out[out>=0];cal.append(dict(month=m,schedule=mode,model='R141_full_compete',buy=threshold,sell=threshold))
  # generate previous-month grid using causal forecast only; evaluation for later calibration. Require accuracy AND economic improvement.
  if mode==0:thresholds=np.full((2,5),np.inf);new_stats=np.zeros((2,5,4),'i8')
  if m>=2:
   baseline=rows[-len(variants)-1];nt=baseline['trades'];nw=baseline['wins'];nc=baseline['net_cents'];pool=quality[(par<0)&eligible];thresholds[mode]=np.quantile(pool,[.97,.985,.995,.999,.9998]);
   for k,t in enumerate(thresholds[mode]):
    c=par.copy();sel=(par<0)&eligible&(quality>t);c[sel]=side[sel];o,st=route(q,d,el,offer(c));z=metrics(r,par,q,d,y3,v3,o,st,mode,'grid',m);dn=z['trades']-nt;dw=z['wins']-nw;dc=z['net_cents']-nc;accdiff=z['wins']*nt-nw*z['trades'];new_stats[mode,k]=[dn,dw,dc,accdiff] # fourth signed accuracy numerator
 # exact compact fixed-entry decisions and full competition ordinals, alongside previous forecast calibration inputs
 np.savez_compressed(O/f'decisions{m}.npz',f=f[j],**save);np.savez_compressed(O/f'pred{m}.npz',p=p[j],y=Y[j],v=v[j],sc=sc,new_stats=new_stats,thresholds=thresholds);pd.DataFrame(rows).to_csv(O/f'monthly_{m}.csv',index=False);pd.DataFrame(cal).to_csv(O/f'calibration_{m}.csv',index=False);(O/f'done{m}').write_text('complete\n');print('done',m,n,len(rows),flush=True)
if __name__=='__main__':main(int(sys.argv[1]))

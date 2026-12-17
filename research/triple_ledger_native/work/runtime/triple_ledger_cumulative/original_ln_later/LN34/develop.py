"""LN34 dual-objective lifecycle study. Historical development blocks, not walk-forward."""
import os
os.environ['OMP_NUM_THREADS']='3';os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,json,time
from pathlib import Path
import numpy as np,pandas as pd,lightgbm as lgb,numba as nb
from sklearn.metrics import roc_auc_score
P=Path(__file__).resolve().parent;W=P/'work';R=P/'results';Q=P.parent/'LN_FULL_RECONSTRUCTION';U=P.parent/'LN31_AUDIT';V=P.parent/'LN33_FIXED_ENTRY';DAY=86400000
sys.path.insert(0,str(P.parent/'LN30_REMEDIATION'));import research as old
src=(U/'uncertain_state.py').read_text();exec(src[src.index('@nb.njit'):src.index('A=[];rng')].replace('cache=True','cache=False'))
parent=[lgb.Booster(model_file=str(U/f'results/uncertain{s}.txt')) for s in range(2)]
fixed=[lgb.Booster(model_file=str(V/f'results/fixed{s}.txt')) for s in range(2)]
DT=old.DT;COLS=np.r_[0:7,11:39,92:112,132:146]
def load(m):
 with np.load(U/f'work/meta{m:02}.npz') as a:t,f,p,y=[a[k] for k in ('t','f','base','ys')]
 q=np.memmap(Q/f'month{m:02}.bin',DT,'r');qi=np.searchsorted(q['t'],t,side='right')-1;assert np.all(q['t'][qi]==t);assert np.all(q['t'][qi+1]==f)
 base=np.column_stack([p,np.log(np.maximum(1e-9,p)),p[:,0]-p[:,1],np.sin(2*np.pi*(t%60000)/60000),np.cos(2*np.pi*(t%60000)/60000),np.sin(2*np.pi*(t%DAY)/DAY),np.cos(2*np.pi*(t%DAY)/DAY)]).astype('f4')
 x=np.column_stack([base,features(t,p,q['b'][qi],q['a'][qi])]);prior=np.column_stack([mo.predict(x,num_threads=3) for mo in parent]).astype('f4');del x
 virtual=np.memmap(V/f'work/feat{m:02}.bin','f4','r',shape=(len(t),96));x=np.column_stack([base,prior,virtual]);prev=np.column_stack([mo.predict(x,num_threads=3) for mo in fixed]).astype('f4');del x
 life=np.memmap(W/f'life{m:02}.bin','f4','r',shape=(len(t),64));geo=np.memmap(U/f'work/geom{m:02}.bin','f4','r',shape=(len(t),170));out=np.memmap(W/f'out{m:02}.bin','f4','r',shape=(len(t),2,8))
 x=np.column_stack([base,prior,prev,(q['a'][qi]-q['b'][qi]).astype('f4'),virtual,life,geo[:,COLS]]).astype('f4');assert np.isfinite(x).all()
 interior=(t%DAY>=120000)&(f%DAY<DAY-32000);tr=(t//DAY%5>=2)&interior;ca=(t//DAY%5==0)&interior;di=(t//DAY%5==1)&interior
 return t,f,y,tr,ca,di,x,out,prev

def oriented(x,s):return np.column_stack([x,np.full(len(x),1-2*s,dtype='f4')])
def fit():
 rng=np.random.default_rng(3402);xx=[];yy=[];oo=[];ww=[];counts=[]
 for m in range(5,10):
  t,f,y,tr,ca,di,x,o,p=load(m);prob=np.where(y.any(1),.72,.14);ix=np.flatnonzero(tr&(rng.random(len(t))<prob));w=(1/prob[ix]).astype('f4');counts.append(dict(month=m,candidates=len(t),fit_candidates=len(ix),valid_outcomes=int(np.isfinite(o).all((1,2)).sum()),features=x.shape[1]+1))
  for s in range(2):xx.append(oriented(x[ix],s));yy.append(y[ix,s]);oo.append(o[ix,s].copy());ww.append(w)
  print('prepared',m,len(ix),flush=True);del x,o
 x=np.concatenate(xx);y=np.concatenate(yy);o=np.concatenate(oo);w=np.concatenate(ww);del xx,yy,oo,ww
 good=np.isfinite(o).all(1);cfg=dict(learning_rate=.10,num_leaves=31,max_bin=63,min_data_in_leaf=90,num_threads=4,verbosity=-1,seed=3402,lambda_l2=7,force_col_wise=True)
 reward=.5*np.clip(o[:,3],-400,400)+.5*np.clip(o[:,5],-400,400)
 for name,mask,label,objective in [('ledger',np.ones(len(y),bool),y,'binary'),('passage',good,o[:,4]==1,'binary'),('reward',good,reward/100,'regression')]:
  st=time.monotonic();mo=lgb.train(dict(cfg,objective=objective),lgb.Dataset(x[mask],label=label[mask],weight=w[mask]),num_boost_round=56);mo.save_model(str(R/f'{name}.txt'));print('fit',name,int(mask.sum()),mo.num_trees(),round(time.monotonic()-st,2),flush=True)
 pd.DataFrame(counts).to_csv(R/'training_receipt.csv',index=False)
def score():
 models=[lgb.Booster(model_file=str(R/f'{n}.txt')) for n in ['ledger','passage','reward']];rows=[]
 for m in range(5,10):
  t,f,y,tr,ca,di,x,o,p=load(m);pred=np.empty((len(t),2,3),'f4')
  for s in range(2):
   xs=oriented(x,s)
   for k,mo in enumerate(models):pred[:,s,k]=mo.predict(xs,num_threads=4)
   for name,c in [('cal',ca),('diagnostic',di)]:
    v=c&np.isfinite(o[:,s]).all(1);rows.append(dict(month=m,block=name,side=s,ledger_auc=roc_auc_score(y[c,s],pred[c,s,0]),prior_auc=roc_auc_score(y[c,s],p[c,s]),passage_auc=roc_auc_score(o[v,s,4]==1,pred[v,s,1]),reward_corr=np.corrcoef(pred[v,s,2],o[v,s,3])[0,1]))
  np.savez(W/f'scores{m:02}.npz',p=p,pred=pred,cal=ca,diag=di);print('scored',m,len(t),flush=True)
 pd.DataFrame(rows).to_csv(R/'auc.csv',index=False)
def evaluate():
 A=[]
 for m in range(5,10):
  z=np.load(U/f'work/meta{m:02}.npz');d=np.load(W/f'scores{m:02}.npz');t,f=z['t'],z['f'];a=old.ref(m);o=np.memmap(W/f'out{m:02}.bin','f4','r',shape=(len(t),2,8));A.append((m,t,f,a,d['cal'],d['diag'],d['p'],d['pred'],o))
 p99=float(np.quantile(np.concatenate([p[c].ravel() for _,_,_,_,c,_,p,_,_ in A]),.99));l99=float(np.quantile(np.concatenate([v[c,:,0].ravel() for _,_,_,_,c,_,_,v,_ in A]),.99));b99=float(np.quantile(np.concatenate([v[c,:,1].ravel() for _,_,_,_,c,_,_,v,_ in A]),.99));rr=np.concatenate([v[c,:,2].ravel() for _,_,_,_,c,_,_,v,_ in A]);rlo,rhi=map(float,np.quantile(rr,[.05,.99]));cap=sum(int(((a[:,2]//DAY%5==0)&(a[:,2]%DAY>=120000)&(a[:,2]%DAY<DAY-32000)).sum()) for _,_,_,a,*_ in A)
 def summar(m,n,t,f,a,ix,s,o,block):
  mp=old.match(f[ix],s[ix],a);side=(s[ix]<0).astype('i4');v=o[ix,side];good=np.isfinite(v).all(1);v=v[good];match=mp>=0;un=~match[good];return dict(month=m,policy=n,block=block,reference=len(a),proposals=len(ix),matches=int(match.sum()),eligible=len(v),win=int((v[:,4]==1).sum()),loss=int((v[:,4]==-1).sum()),positive30=int((v[:,3]>0).sum()),sum30=float(v[:,3].sum(dtype='f8')/100),sumbar=float(v[:,5].sum(dtype='f8')/100),sum_mfe=float(v[:,6].sum(dtype='f8')/100),sum_mae=float(v[:,7].sum(dtype='f8')/100),unmatched_eligible=int(un.sum()),unmatched_sum30=float(v[un,3].sum(dtype='f8')/100),unmatched_win=int((v[un,4]==1).sum()))
 def selected(a,c):return a[(a[:,2]//DAY%5==c)&(a[:,2]%DAY>=120000)&(a[:,2]%DAY<DAY-32000)]
 rows=[];settings={};ledgers={}
 for m,t,f,a,c,d,p,v,o in A:
  for control,fn in [('LN31_actual','forward_0'),('LN33_actual','forward_1')]:
   q=pd.read_csv(V/f'results/{fn}_{m:02}.csv.gz');ix=np.searchsorted(t,q.decision_time_msc.to_numpy());assert np.array_equal(t[ix],q.decision_time_msc);assert np.array_equal(f[ix],q.fill_time_msc);s=np.ones(len(t),'i1');s[ix]=q.side
   rows.append(summar(m,control,t,f,a,ix,s,o,'all'));rows.append(summar(m,control,t,f,selected(a,0),ix[c[ix]],s,o,'cal'));rows.append(summar(m,control,t,f,selected(a,1),ix[d[ix]],s,o,'diag'))
 for n,wl,we,wr,cd in [('recalibrated_parent',0,0,0,1500),('lifecycle_ledger',1,0,0,1500),('dual_15',.5,.15,.5,1500),('dual_35',.5,.35,.5,1500),('dual_60',.5,.60,.5,1500),('economic_only',0,1,.5,1500),('dual_fast',.5,.35,.5,500)]:
  scores=[]
  for m,t,f,a,c,d,p,v,o in A:
   ledger=(1-wl)*p/p99+wl*v[:,:,0]/l99;econ=(1-wr)*v[:,:,1]/b99+wr*np.clip((v[:,:,2]-rlo)/(rhi-rlo),0,2);scores.append(((1-we)*ledger+we*econ).astype('f4'))
  lo=0.;hi=max(float(s.max()) for s in scores)+1e-5
  for _ in range(23):
   th=(lo+hi)/2;ncal=sum(int(c[old.admit(t,s.max(1),th,cd)].sum()) for (_,t,_,_,c,_,_,_,_),s in zip(A,scores));lo,hi=(th,hi) if ncal>cap else (lo,th)
  settings[n]=dict(threshold=hi,cooldown_ms=cd,ledger_weight=wl,economic_weight=we,reward_weight=wr);ledgers[n]=[]
  for (m,t,f,a,c,d,p,v,o),z in zip(A,scores):
   ix=old.admit(t,z.max(1),hi,cd);s=np.where(z[:,0]>=z[:,1],1,-1).astype('i1');rows.append(summar(m,n,t,f,a,ix,s,o,'all'));rows.append(summar(m,n,t,f,selected(a,0),ix[c[ix]],s,o,'cal'));rows.append(summar(m,n,t,f,selected(a,1),ix[d[ix]],s,o,'diag'));ledgers[n].append((m,t,f,a,ix,s,z.max(1)))
  print('policy',n,flush=True)
 df=pd.DataFrame(rows);df.to_csv(R/'monthly.csv',index=False);g=df.groupby(['policy','block']).sum(numeric_only=True).drop(columns='month');g['recall']=g.matches/g.reference;g['precision']=g.matches/g.proposals;g['mean30']=g.sum30/g.eligible;g['meanbar']=g.sumbar/g.eligible;g['barrier_win_rate']=g.win/g.eligible;g['mean_mfe']=g.sum_mfe/g.eligible;g['mean_mae']=g.sum_mae/g.eligible;g['unmatched_mean30']=g.unmatched_sum30/g.unmatched_eligible;g['unmatched_win_rate']=g.unmatched_win/g.unmatched_eligible;g.to_csv(R/'summary.csv');print(g.loc[(slice(None),'all'),['proposals','matches','recall','precision','mean30','meanbar','barrier_win_rate','unmatched_mean30']].to_string(),flush=True);print(g.loc[(slice(None),'cal'),['proposals','matches','mean30','meanbar']].to_string(),flush=True)
 cal=g.xs('cal',level='block');valid=cal.loc[list(settings)];bestledger=str(valid.matches.idxmax());feas=valid[valid.matches>=.95*cal.loc['LN33_actual','matches']];bestecon=str(feas.meanbar.idxmax()) if len(feas) else bestledger
 chosen=sorted(set([bestledger,bestecon,'economic_only','recalibrated_parent']));(R/'settings.json').write_text(json.dumps(dict(normalization=dict(parent99=p99,ledger99=l99,passage99=b99,reward_lo=rlo,reward_hi=rhi),cap=cap,settings=settings,selected=chosen,ledger=bestledger,dual=bestecon),indent=2))
 for n in chosen:
  for m,t,f,a,ix,s,z in ledgers[n]:
   mp=old.match(f[ix],s[ix],a);pd.DataFrame(dict(decision_time_msc=t[ix],fill_time_msc=f[ix],side=s[ix],score=z[ix],target_id=np.where(mp>=0,a[np.maximum(mp,0),0],-1))).to_csv(R/f'{n}_{m:02}.csv.gz',index=False,compression='gzip')
if __name__=='__main__':
 for cmd in sys.argv[1:]:{'fit':fit,'score':score,'eval':evaluate}[cmd]()

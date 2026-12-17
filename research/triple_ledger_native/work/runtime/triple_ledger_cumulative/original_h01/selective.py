from research import *
import warnings
warnings.filterwarnings('ignore',message='X does not have valid feature names')
# Separate regression per side and causal lifecycle class, pooled across age stages. Fit earlier days, calibrate later days.
TH=np.array([0,.02,.05,.10,.20,.35,.50,.75,1.,1.5,2.,np.inf]);STATE=['initial','reclaim','positive']
def learn(m,md):
 x,y,s,t,src=train_data(m-1,0);split=np.quantile(t,.65);tr=t<split-30000;ca=t>=split;stage=x[:,:-1,27].astype(int);target=y[:,:-1]-y[:,-1,None];z=x[:,:-1];mods={};P=np.full((len(x),K-1),-np.inf,np.float32);C=P.copy();receipt=[]
 for side in (0,1):
  for state in range(3):
   a=tr[:,None]&(s==side)[:,None]&(stage==state);xx=z[a];yy=target[a];assert len(xx)>100;w=np.ones(len(yy),np.float32)
   # fit downside probability/size and economic incremental value in separate heads; no same-month outcomes
   co=ridgefit(xx,yy,w);mods[side,state,'ridge']=co
   mod=LGBMRegressor(n_estimators=48,num_leaves=19,min_child_samples=180,learning_rate=.06,reg_lambda=12,verbosity=-1,n_jobs=2,random_state=220+side*3+state).fit(xx,yy);mods[side,state,'tree']=mod;mod.booster_.save_model(str(md/f'tree_{side}_{state}.txt'))
   a=ca[:,None]&(s==side)[:,None]&(stage==state);P[a]=predict_ridge(z[a],co);C[a]=mod.predict(z[a]);receipt.append(dict(month=m,side=side,state=state,fit_rows=len(xx),cal_rows=int(a.sum()),train_cut_ms=int(split)))
 np.savez_compressed(md/'ridge.npz',**{f'{s}_{k}':mods[s,k,'ridge'] for s in (0,1) for k in range(3)})
 # calibration on independent later days, with whole trade replay. Each expert must have >=40 interventions and positive daily-block evidence.
 def cal(pred,utility):
  thresholds=np.full((2,3),np.inf);results=[];u=y-.15*np.maximum(-y,0) if utility else y
  for side in (0,1):
   for st in range(3):
    ix=np.flatnonzero(ca&(s==side));z0=pred[ix];eligible=stage[ix]==st;best=(0.,np.inf,0,0,0.)
    for th in TH[:-1]:
     hit=eligible&(z0>=th);has=hit.any(1);jj=ix[has];k=hit[has].argmax(1);d=u[jj,k]-u[jj,-1];days=t[jj]//86400000
     # conservative daily aggregate sign and lower-bound criterion; exploratory, not independent significance
     ds=np.array([d[days==day].sum() for day in np.unique(days)]);total=float(d.sum());lcb=float(ds.mean()-1.0*ds.std(ddof=1)/np.sqrt(len(ds))) if len(ds)>1 else -np.inf
     if len(d)>=40 and len(ds)>=3 and lcb>0 and total>best[0]:best=(total,float(th),len(d),len(ds),lcb)
    thresholds[side,st]=best[1];results.append(dict(month=m,side=side,state=st,utility=int(utility),threshold=best[1],cal_delta=best[0],cal_interventions=best[2],cal_days=best[3],daily_lcb=best[4]))
  return thresholds,results
 cals={};calrows=[]
 for nm,p in [('ridge',P),('tree',C)]:
  for u in (0,1):
   k=nm+('_risk' if u else '');th,rows=cal(p,u);cals[k]=th;calrows.extend([dict(model=k,**r) for r in rows])
 np.savez(md/'thresholds.npz',**cals);return mods,cals,receipt,calrows

def main(m):
 q=raw(m);r=load_entries(m,'R99 broad');f,s=r['fill_ordinal'],r['side'];x,req,fill,mark,meta=scan(q,f,s);md=D/f'selective_models_{m:02}';md.mkdir(exist_ok=True);receipt=[];cal=[];pred={};cals={}
 if m>1:
  mods,cals,receipt,cal=learn(m,md)
  for nm in ('ridge','tree'):
   a=np.full((len(f),K-1),-np.inf,np.float32)
   for side in (0,1):
    for st in range(3):
     ix=(s==side)[:,None]&(x[:,:-1,27]==st)&(req[:,:-1]>=0);xx=x[:,:-1][ix];mod=mods[side,st,nm];a[ix]=predict_ridge(xx,mod) if nm=='ridge' else mod.predict(xx)
   pred[nm]=a
 else:
  cals={k:np.full((2,3),np.inf) for k in ['ridge','tree','ridge_risk','tree_risk']};pred={nm:np.full((len(f),K-1),-np.inf) for nm in ['ridge','tree']}
 choices={'timer28':np.full(len(f),K-1,np.int8)};states=x[:,:-1,27].astype(int)
 for name,th in cals.items():
  nm=name.split('_')[0];score=pred[nm];limit=th[s[:,None],states];hit=np.isfinite(limit)&(score>=limit)&(req[:,:-1]>=0)
  for st in ([0,1,2,-1] if name in ['ridge','tree'] else [-1]):
   z=hit if st<0 else hit&(states==st);k=name+('_'+STATE[st] if st>=0 else '_joint');choices[k]=np.where(z.any(1),z.argmax(1),K-1).astype(np.int8)
 rows=[];pairs=[];out={};allv={}
 for name,a in choices.items():
  for cap in ([0,2] if name.endswith('joint') else [0]):
   key=name+(f'_guard{cap}' if cap else '');rq,e,v,obs,g,uncertain=execute(q,f,s,req,meta,a,cap);allv[key]=v;out[key+'_request']=np.where(rq>=0,rq-f,-1).astype(np.int16);out[key+'_exit']=np.where(e>=0,e-f,-1).astype(np.int16)
   for label,k in [('ALL',np.ones(len(f),bool)),('BUY',s==0),('SELL',s==1)]:rows.append(dict(month=m,config='R99 broad',policy=key,side=label,interventions=int(((a<K-1)&k).sum()),**stats(v[k],obs[k],e[k],rq[k],f[k],s[k],meta[k],q,g[k],uncertain[k])))
 base=allv['timer28']
 for name,v in allv.items():
  k=(v!=NA)&(base!=NA);d=v[k].astype(np.int64)-base[k];pairs.append(dict(month=m,config='R99 broad',policy=name,common=int(k.sum()),delta_cents=int(d.sum()),improved=int((d>0).sum()),damaged=int((d<0).sum()),rescued=int(((v>0)&(base<=0)&k).sum()),lost=int(((v<=0)&(base>0)&k).sum())))
 np.savez_compressed(D/f'selective_decisions_{m:02}.npz',**out);pd.DataFrame(rows).to_csv(D/f'selective_monthly_{m}.csv',index=False);pd.DataFrame(pairs).to_csv(D/f'selective_paired_{m}.csv',index=False);(D/f'selective_fit_{m}.json').write_text(json.dumps(receipt));pd.DataFrame(cal).to_csv(D/f'selective_calibration_{m}.csv',index=False);print('DONE SELECTIVE',m,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))

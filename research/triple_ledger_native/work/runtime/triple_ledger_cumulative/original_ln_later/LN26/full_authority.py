"""Third cycle: full six-score conditional authority, one-target competition weighting,
and stability-aware two-block calibration. Parent and cycles 1/2 remain immutable."""
from rank_router import *
from query_features import features as r1_features
F=O/'full';F.mkdir(exist_ok=True)
FULL_FN=FN+[f'{m}_{f}' for m in NAMES[:2] for f in ['same','opp','same_delta1','opp_delta1','same_delta5','age','observed']]
def augment_full(r,m):return np.column_stack([augment(r,m),r1_features(r,m)]).astype('f4')
def labels_weights(r,a,meta):
 # Historical target proximity/competition weights are fit-only, not runtime features.
 # For each role and side, each eligible candidate maps to its nearest reference within 1s.
 # Duplicate candidates do not multiply the target's total training influence.
 out=[]
 for role in [0,1]:
  y=np.zeros(len(r['t']),np.int8);weight=np.ones(len(y),'f4');leg=meta.leg.to_numpy();z=leg==1 if role==0 else leg>1
  for d in [-1,1]:
   ix=np.flatnonzero(r['side']==d);tt=r['fill'][ix];ref=a[z&(a[:,4]==d),2];p=np.searchsorted(ref,tt);l=np.maximum(p-1,0);h=np.minimum(p,len(ref)-1);best=np.where(np.abs(ref[l]-tt)<=np.abs(ref[h]-tt),l,h);dist=np.abs(ref[best]-tt);ok=dist<=1000;y[ix[ok]]=1;fit_ok=ok&(r["t"][ix]<CUT-5000)&(r["fill"][ix]<CUT);counts=np.maximum(1,np.bincount(best[fit_ok],minlength=len(ref)));w=(1./np.sqrt(counts[best[ok]]))*(1.25-.5*dist[ok]/1000.);weight[ix[ok]]=w.astype('f4')
  # normalize positive weights on fit partition only, avoid calibration/eval aggregate information
  train=(r['t']<CUT-5000)&(r['fill']<CUT);weight[y>0]/=np.mean(weight[train&(y>0)]);out.append((y,weight))
 return out

def fit_full(r,x,a,meta):
 ys=labels_weights(r,a,meta);tr=(r['t']<CUT-5000)&(r['fill']<CUT);models={}
 def fit(name,idx,y,weight,rounds):
  params=dict(PARAM);params.update(num_leaves=23,max_depth=5,min_data_in_leaf=100,lambda_l2=6)
  mod=lgb.train(params,lgb.Dataset(x[idx],label=y[idx],weight=weight[idx],feature_name=FULL_FN),num_boost_round=rounds);mod.save_model(str(F/(name+'.lgb')));models[name]=mod;print('fit',name,int(idx.sum()),int(y[idx].sum()),flush=True)
 # Standard eligibility global head; conditional heads use competition-weighted role labels.
 fit('pooled',tr,r['y'],np.ones(len(tr),'f4'),110)
 for k,(y,w) in enumerate(ys):
  for i in [-1,*range(6)]:fit(f'rank{k}_{i}',tr if i<0 else tr&(r['X'][:,i]>0),y,w,100 if i<0 else 70)
 (F/'fit.json').write_text(json.dumps(dict(features=FULL_FN,training_rows=int(tr.sum()),weight='inverse sqrt nearest-target candidate multiplicity x proximity; positive mean normalized fit only',fit_boundary=CUT),indent=2));return models

def predict_full(r,x,m):
 base=BM.predict(r['X']);alt=m['pooled'].predict(x);q=[];au=[]
 for k in range(2):
  p=m[f'rank{k}_-1'].predict(x);e=np.column_stack([m[f'rank{k}_{i}'].predict(x) for i in range(6)]);u=.65*e+.35*p[:,None];u[r['X'][:,:6]==0]=-1;au.append(u.argmax(1).astype('i4'));q.append(.55*u.max(1)+.45*p)
 return base,alt,q[0],q[1],au[0],au[1]

def calibrate_full(r,pr,a):
 z=r['t']>=CUT;rr=sub(r,z);pp=tuple(p[z] for p in pr);a=a[a[:,2]>=CUT];split=int(pd.Timestamp('2026-05-24T00:00:00Z').timestamp()*1000);baseix=select(rr['t'],pp[0],B['threshold'],B['cooldown']);bh,_=match_detail(rr['fill'][baseix],rr['side'][baseix],a);base=metric(rr,a,baseix);p1=a[:,2]<split;base_blocks=[int((bh&p1).sum()),int((bh&~p1).sum())];rows=[];safe=[]
 # Global admission score; no phase-specific thresholds or quotas. Prefer robust calibration on two chronological blocks.
 for blend in [.15,.35,.6,1.]:
  for boost in [1.,1.5,2.,2.75]:
   for rearm,cd,pen,anchor in [(1.,1500,0.,.5),(.7,1500,.012,.5),(.5,1000,.025,.5),(.7,1500,.012,.8),(.7,1500,.012,.2)]:
    score=(1-blend)*(anchor*pp[0]+(1-anchor)*pp[1])+blend*(pp[2]+boost*pp[3]);
    for threshold in np.unique(np.quantile(score,np.linspace(.48,.76,22))):
     g=dict(threshold=float(threshold),blend=blend,boost=boost,rearm=rearm,cd=cd,pen=pen,anchor=anchor);ix,au=execute(rr,pp,g);m=metric(rr,a,ix);h,_=match_detail(rr['fill'][ix],rr['side'][ix],a);blocks=[int((h&p1).sum()),int((h&~p1).sum())];row=dict(**g,**m,block1=blocks[0],block2=blocks[1],worst_relative_gain=min(blocks[i]/base_blocks[i]-1 for i in range(2)));rows.append(row)
     if .95<=m['volume_ratio']<=1.15 and m['proposals']<=base['proposals']:safe.append(row)
 robust=[v for v in safe if v['worst_relative_gain']>=0];chosen={'full_best':max(robust or safe,key=lambda g:(g['correct'],g['worst_relative_gain'],g['precision'])),'full_robust':max(safe,key=lambda g:(g['worst_relative_gain'],g['correct'],g['precision']))}
 late=[v for v in safe if v['late_correct']>=35 and v['correct']>=.97*base['correct']]
 if late:chosen['full_balanced']=max(late,key=lambda g:(g['correct'],g['worst_relative_gain'],g['precision']))
 (F/'selected.json').write_text(json.dumps(dict(base=base,base_blocks=base_blocks,chosen=chosen,rule='maximize correct under 95-115% volume and parent proposal cap; prefer nonnegative gain both blocks; secondary max worst block and late cohort diagnostic'),indent=2));pd.DataFrame(rows).to_csv(F/'calibration.csv',index=False);print('cal',chosen,flush=True);return chosen

def eval_full(models,chosen):
 rows=[];coh=[];att=[];qa=[]
 for month in range(5,10):
  r=prepare(month);x=augment_full(r,month);a,meta=target(month);pr=predict_full(r,x,models);baseix=select(r['t'],pr[0],B['threshold'],B['cooldown']);bh,_=match_detail(r['fill'][baseix],r['side'][baseix],a)
  k=int(np.searchsorted(r['t'],r['t'][30000],side='left'));rp=sub(r,slice(0,k));xp=augment_full(rp,month);assert np.array_equal(xp,x[:k]);pp=predict_full(rp,xp,models);assert all(np.max(np.abs(v[:k]-w))<1e-12 for v,w in zip(pr,pp))
  for name,g in chosen.items():
   ix,au=execute(r,pr,g);ip,ap=execute(rp,pp,g);assert np.array_equal(ip,ix[ix<k]) and np.array_equal(ap,au[ix<k]);h,mp=match_detail(r['fill'][ix],r['side'][ix],a);mm=metric(r,a,ix);rows.append(dict(name=name,month=month,**mm,new=int((h&~bh).sum()),lost=int((bh&~h).sum())))
   for lo,hi in [(0,5),(5,10),(10,20),(20,30),(30,45),(45,60)]:
    mk=(a[:,2]%60000>=lo*1000)&(a[:,2]%60000<hi*1000);coh.append(dict(name=name,month=month,phase=f'{lo}-{hi-1}',ledger=int(mk.sum()),correct=int((h&mk).sum()),proposals=int(((r['t'][ix]%60000>=lo*1000)&(r['t'][ix]%60000<hi*1000)).sum())))
   for i in range(6):
    z=au==i;att.append(dict(name=name,month=month,authority=NAMES[i],proposals=int(z.sum()),correct=int((z&(mp>=0)).sum())))
   pd.DataFrame(dict(decision_time_msc=r['t'][ix],fill_time_msc=r['fill'][ix],side=r['side'][ix],authority=au,target_id=np.where(mp>=0,a[np.maximum(mp,0),0],-1))).to_csv(F/f'{name}_{month:02}.csv.gz',index=False);qa.append(dict(name=name,month=month,prefix=k,admissions=len(ip)))
  print('eval',month,[v for v in rows if v['month']==month],flush=True)
 d=pd.DataFrame(rows);d.to_csv(F/'monthly.csv',index=False);pd.DataFrame(coh).to_csv(F/'phase.csv',index=False);pd.DataFrame(att).to_csv(F/'authority.csv',index=False);(F/'prefix_qa.json').write_text(json.dumps(qa,indent=2));q=d[d.month>=6].groupby('name').agg(proposals=('proposals','sum'),correct=('correct','sum'),late=('late_correct','sum'),new=('new','sum'),lost=('lost','sum'),min_volume=('volume_ratio','min'),max_volume=('volume_ratio','max'));q['recall']=q.correct/109193;q['precision']=q.correct/q.proposals;q.to_csv(F/'summary.csv');print(q.to_string(),flush=True)
if __name__=='__main__':
 r=prepare(5);x=augment_full(r,5);a,meta=target(5);models=fit_full(r,x,a,meta);chosen=calibrate_full(r,predict_full(r,x,models),a);eval_full(models,chosen)

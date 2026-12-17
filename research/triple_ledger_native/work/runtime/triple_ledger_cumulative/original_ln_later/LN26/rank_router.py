"""Second-cycle LN26: rank-conditioned expert authority with causal admission state.
Historical rank labels only during fit. The runtime rank proxy is own prior admission,
not historical trade rank or position state. No phase threshold or runtime volume target.
"""
from research import *
from forensics import near
R=O/'rank';R.mkdir(exist_ok=True)
def load_first():return {k:lgb.Booster(model_file=str(O/(k+'.lgb'))) for k in ['pooled','timing','direction','wait']+['expert'+str(i) for i in range(6)]}
def rank_labels(r,a,meta):
 out=[]
 for k in [0,1]:
  z=meta.leg.to_numpy()==1 if k==0 else meta.leg.to_numpy()>1;y=np.zeros(len(r['t']),np.int8)
  for side in [-1,1]:
   ix=r['side']==side;y[ix]=near(r['fill'][ix],a[z&(a[:,4]==side),2])
  out.append(y)
 return out

def fit_rank(r,x,a,meta):
 ys=rank_labels(r,a,meta);train=(r['t']<CUT-5000)&(r['fill']<CUT);models={}
 for k,y in enumerate(ys):
  for i in [-1,*range(6)]:
   z=train if i<0 else train&(r['X'][:,i]>0);p=dict(PARAM);p.update(num_leaves=15,min_data_in_leaf=85,lambda_l2=8)
   name=f'rank{k}_{i}';mod=lgb.train(p,lgb.Dataset(x[z],label=y[z],feature_name=FN),num_boost_round=75 if i<0 else 55);mod.save_model(str(R/(name+'.lgb')));models[name]=mod;print('fit',name,int(z.sum()),int(y[z].sum()),flush=True)
 return models

def predict(r,x,m,f):
 base=BM.predict(r['X']);ss,w,auth=scores(r,x,f);q=[];au=[]
 for k in range(2):
  p=m[f'rank{k}_-1'].predict(x);e=np.column_stack([m[f'rank{k}_{i}'].predict(x) for i in range(6)]);u=.6*e+.4*p[:,None];u[r['X'][:,:6]==0]=-1;au.append(u.argmax(1).astype('i4'));q.append(.55*u.max(1)+.45*p)
 return base,ss['authority_max'],q[0],q[1],au[0],au[1]
@nb.njit(cache=True)
def ranked(t,d,base,alt,p0,p1,a0,a1,threshold,blend,boost,rearm,cd,pen,anchor):
 n=0;i=0;out=np.empty(len(t),np.int32);auth=np.empty(len(t),np.int32);last=-10**18;minute=-1;count=0;prevside=0
 while i<len(t):
  j=i+1;now=t[i]
  while j<len(t) and t[j]==now:j+=1
  mm=now//60000
  if mm!=minute:minute=mm;count=0
  best=i;ba=-1;bu=-1e9
  for k in range(i,j):
   # First and rearm heads have distinct competence. Authority can switch only among current supporters.
   # A prior own admission makes subsequent-entry posterior more relevant, not certain.
   if count==0:
    rank=p0[k]+boost*p1[k];ai=a0[k] if p0[k]>=boost*p1[k] else a1[k]
   else:
    rank=rearm*p0[k]+boost*p1[k];ai=a0[k] if rearm*p0[k]>=boost*p1[k] else a1[k]
   prior=anchor*base[k]+(1-anchor)*alt[k];u=(1-blend)*prior+blend*rank
   # penalty for an actual recent same-minute admission, not for a particular phase.
   if count>0:u-=pen*np.exp(-(now-last)/3500.)*(1. if prevside==d[k] else .5)
   if u>bu:best=k;bu=u;ba=ai
  if bu>=threshold and now-last>=cd:
   out[n]=best;auth[n]=ba;n+=1;last=now;prevside=d[best];count+=1
  i=j
 return out[:n],auth[:n]
def execute(r,pr,g):return ranked(r['t'],r['side'],*pr,g['threshold'],g['blend'],g['boost'],g['rearm'],g['cd'],g['pen'],g['anchor'])
def calibration(r,pr,a):
 z=r['t']>=CUT;rr=sub(r,z);pp=tuple(p[z] for p in pr);a=a[a[:,2]>=CUT];base=metric(rr,a,select(rr['t'],pp[0],B['threshold'],B['cooldown']));rows=[];safe=[]
 # Predeclared authority blending and rank cost; global thresholds only. All evaluated on May calibration.
 for blend in [.2,.45,.7,1.]:
  for boost in [1.,1.6,2.4,3.2]:
   for rearm,cd,pen,anchor in [(1.,1500,0.,1.),(.65,1500,.015,1.),(.35,1000,.025,1.),(.65,1500,.015,.5),(.35,500,.04,.5)]:
    score=(1-blend)*(anchor*pp[0]+(1-anchor)*pp[1])+blend*(pp[2]+boost*pp[3]);
    for threshold in np.unique(np.quantile(score,np.linspace(.48,.76,20))):
     g=dict(threshold=float(threshold),blend=blend,boost=boost,rearm=rearm,cd=cd,pen=pen,anchor=anchor);ix,au=execute(rr,pp,g);m=metric(rr,a,ix);row=dict(**g,**m);rows.append(row)
     if .95<=m['volume_ratio']<=1.15 and m['proposals']<=base['proposals']:safe.append(row)
 chosen={'rank_best':max(safe,key=lambda g:(g['correct'],g['precision']))}
 late_safe=[g for g in safe if g['late_correct']>=35 and g['correct']>=.97*base['correct']]
 if late_safe:chosen['rank_balanced']=max(late_safe,key=lambda g:(g['correct'],g['precision'],g['late_correct']))
 # Additional Pareto diagnostic, chosen before historical evaluation, no eval feedback.
 chosen['rank_late']=max(safe,key=lambda g:(g['correct']+1.5*g['late_correct'],g['precision']))
 (R/'selected.json').write_text(json.dumps(dict(base=base,chosen=chosen),indent=2));pd.DataFrame(rows).to_csv(R/'calibration.csv',index=False);print('cal',chosen,flush=True);return chosen

def evaluate_rank(m,f,chosen):
 rows=[];coh=[];att=[];qa=[]
 for month in range(5,10):
  r=prepare(month);x=augment(r,month);a,meta=target(month);pr=predict(r,x,m,f);baseix=select(r['t'],pr[0],B['threshold'],B['cooldown']);bh,_=match_detail(r['fill'][baseix],r['side'][baseix],a)
  k=int(np.searchsorted(r['t'],r['t'][30000],side='left'));rp=sub(r,slice(0,k));xp=augment(rp,month);assert np.array_equal(xp,x[:k]);pp=predict(rp,xp,m,f);assert all(np.max(np.abs(v[:k]-w))<1e-12 for v,w in zip(pr,pp));
  for name,g in chosen.items():
   ix,au=execute(r,pr,g);ip,ap=execute(rp,pp,g);assert np.array_equal(ip,ix[ix<k]) and np.array_equal(ap,au[ix<k]);h,mp=match_detail(r['fill'][ix],r['side'][ix],a);mm=metric(r,a,ix);row=dict(name=name,month=month,**mm,new=int((h&~bh).sum()),lost=int((bh&~h).sum()));rows.append(row)
   for lo,hi in [(0,5),(5,10),(10,20),(20,30),(30,45),(45,60)]:
    mk=(a[:,2]%60000>=lo*1000)&(a[:,2]%60000<hi*1000);coh.append(dict(name=name,month=month,phase=f'{lo}-{hi-1}',ledger=int(mk.sum()),correct=int((h&mk).sum()),proposals=int(((r['t'][ix]%60000>=lo*1000)&(r['t'][ix]%60000<hi*1000)).sum())))
   for i in range(6):
    z=au==i;att.append(dict(name=name,month=month,authority=NAMES[i],proposals=int(z.sum()),correct=int((z&(mp>=0)).sum())))
   pd.DataFrame(dict(decision_time_msc=r['t'][ix],fill_time_msc=r['fill'][ix],side=r['side'][ix],authority=au,target_id=np.where(mp>=0,a[np.maximum(mp,0),0],-1))).to_csv(R/f'{name}_{month:02}.csv.gz',index=False)
   qa.append(dict(name=name,month=month,prefix=k,admissions=len(ip)))
  print('eval',month,[v for v in rows if v['month']==month],flush=True)
 d=pd.DataFrame(rows);d.to_csv(R/'monthly.csv',index=False);pd.DataFrame(coh).to_csv(R/'phase.csv',index=False);pd.DataFrame(att).to_csv(R/'authority.csv',index=False);(R/'prefix_qa.json').write_text(json.dumps(qa,indent=2));q=d[d.month>=6].groupby('name').agg(proposals=('proposals','sum'),correct=('correct','sum'),late=('late_correct','sum'),new=('new','sum'),lost=('lost','sum'),min_volume=('volume_ratio','min'),max_volume=('volume_ratio','max'));q['recall']=q.correct/109193;q['precision']=q.correct/q.proposals;q.to_csv(R/'summary.csv');print(q.to_string(),flush=True)
if __name__=='__main__':
 r=prepare(5);x=augment(r,5);a,meta=target(5);f=load_first();m=fit_rank(r,x,a,meta);chosen=calibration(r,predict(r,x,m,f),a);evaluate_rank(m,f,chosen)

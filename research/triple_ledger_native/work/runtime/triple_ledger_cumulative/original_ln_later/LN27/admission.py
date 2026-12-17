"""LN27 iterative historical development. No target is read by the admission kernel."""
from fit import *
SD=np.dtype([('t','<i8'),('fill','<i8'),('mask','<i4'),('p','<f4',(5,))]);
def scores(m):return np.memmap(W/f'scores{m:02}.bin',dtype=SD,mode='r')
def calblock(t):return cal(t)&(t%DAY>=5000)&(t%DAY<DAY-5000)
def parent(m,b):
 d=pd.read_csv(PAR/f'full_best_{m:02}.csv.gz');ix=np.searchsorted(b['t'],d.decision_time_msc.to_numpy('i8'));assert np.array_equal(b['t'][ix],d.decision_time_msc) and np.array_equal(b['fill'][ix],d.fill_time_msc);return d,ix

def pfeatures(m,b,d,ix):
 f=load(m);s=d.side.to_numpy('i4');auth=d.authority.to_numpy('i4');p=b['p'][ix];return np.column_stack([f['x'][ix],p,s,np.eye(6,dtype='f4')[auth]]).astype('f4')
def fit_parent():
 xs=[];ys=[]
 for m in range(5,10):
  b=scores(m);d,ix=parent(m,b);x=pfeatures(m,b,d,ix);a,leg=target(m);s=d.side.to_numpy();t=d.fill_time_msc.to_numpy('i8');y=np.zeros(len(t),np.int8)
  for side in [-1,1]:
   j=np.flatnonzero(s==side);ref=a[a[:,4]==side,2];k=np.searchsorted(ref,t[j]-1000);y[j]=(k<len(ref))&(ref[np.minimum(k,len(ref)-1)]<=t[j]+1000)
  z=fitmask(d.decision_time_msc.to_numpy('i8'),t);xs.append(x[z]);ys.append(y[z]);print('parent fit',m,int(z.sum()),int(y[z].sum()),flush=True)
 x=np.concatenate(xs);y=np.concatenate(ys);model=lgb.train(dict(objective='binary',learning_rate=.09,num_leaves=23,max_depth=5,min_data_in_leaf=100,max_bin=63,num_threads=4,verbosity=-1,seed=2702,lambda_l2=5,deterministic=True,force_col_wise=True),lgb.Dataset(x,label=y),num_boost_round=60);export(model,'parent_reliability');(R/'parent_fit.json').write_text(json.dumps({'rows':len(y),'positive':int(y.sum()),'features':x.shape[1]},indent=2));return model
@nb.njit(cache=True)
def admit(t,score,side,role,ps,pd,threshold,ratio,cd,rearm,conflict):
 # each row a distinct observed timestamp; parent and novel may coincide; no future candidates or ledger labels.
 n=len(t);idx=np.empty(n,np.int32);ds=np.empty(n,np.int8);ch=np.empty(n,np.int8);k=0;last=-1000000000;lastside=0;lastminute=-1;count=0
 for i in range(n):
  tt=t[i];minute=tt//60000
  if minute!=lastminute:count=0;lastminute=minute
  v=score[i]*(1+rearm*(role[i]-.5)*(1 if count>0 else -1));p=ps[i]*ratio
  if v>=p:val=v;d=side[i];c=0
  else:val=p;d=pd[i];c=1
  if val<threshold or d==0 or tt-last<cd:continue
  if conflict>0 and d!=lastside and tt-last<conflict:continue
  idx[k]=i;ds[k]=d;ch[k]=c;k+=1;last=tt;lastside=d;count+=1
 return idx[:k],ds[:k],ch[:k]
def arrays(m,model,variant,calonly):
 b=scores(m);t=b['t'].copy();f=b['fill'].copy();mask=b['mask'].copy();p=b['p'].copy();a,leg=target(m);ps=np.zeros(len(t),'f4');pdside=np.zeros(len(t),'i1')
 if variant.startswith('coop') and m>=5:
  d,ix=parent(m,b);ps[ix]=model.predict(pfeatures(m,b,d,ix),num_threads=4);pdside[ix]=d.side.to_numpy('i1')
 if variant=='renewal':v=p[:,:2];allowed=(mask&1)>0
 elif variant=='marked':v=p[:,:2];allowed=(mask&2)>0
 elif variant=='direct':v=p[:,:2];allowed=(mask&3)>0
 elif variant=='factor':v=p[:,2:4];allowed=(mask&3)>0
 else:v=(p[:,:2]+p[:,2:4])*.5;allowed=(mask&3)>0
 score=v.max(1);side=np.where(v[:,0]>=v[:,1],1,-1).astype('i1');score[~allowed]=0;side[~allowed]=0;role=p[:,4]
 if calonly:
  z=calblock(t)&calblock(f);t,f,score,side,role,ps,pdside=[x[z] for x in [t,f,score,side,role,ps,pdside]];am=calblock(a[:,2]);a=a[am];leg=leg[am]
 return (t,f,score,side,role,ps,pdside,a,leg)
def grade(arr,cfg):
 t,f,v,d,r,ps,pd,a,leg=arr;ix,ds,ch=admit(t,v,d,r,ps,pd,cfg['threshold'],cfg['ratio'],cfg['cd'],cfg['rearm'],cfg['conflict']);h,mp=match(f[ix],ds,a);return ix,ds,ch,h,mp

def search(model,variant,months):
 arrs=[arrays(m,model,variant,True) for m in months];vol=np.array([len(a[7]) for a in arrs]);parent_cap=None
 if variant.startswith('coop'):
  parent_cap=[]
  for m in months:
   d=pd.read_csv(PAR/f'full_best_{m:02}.csv.gz');parent_cap.append(int((calblock(d.decision_time_msc.to_numpy('i8'))&calblock(d.fill_time_msc.to_numpy('i8'))).sum()))
 # threshold range on actual calibrated new-event score distribution, not target quotas in inference.
 sample=np.concatenate([a[2][a[2]>0][::8] for a in arrs]);quant=np.unique(np.quantile(sample,[.88,.90,.92,.94,.95,.96,.965,.97,.975,.98,.9825,.985,.9875,.99,.9925,.995,.997]))
 # Parent score ratio is channel calibration, not phase-specific quotas. For coop add thresholds from parent score range.
 rows=[];configs=[]
 ratios=[0.] if not variant.startswith('coop') else [.15,.25,.4,.6,.8,1.]
 rearm=[0.] if variant in ('renewal','marked','direct','factor') else [0.,.25,.6]
 for ratio in ratios:
  for re in rearm:
   for cd in [1000,1500,2500]:
    for thr in quant:
     configs.append(dict(threshold=float(thr),ratio=ratio,cd=cd,rearm=re,conflict=0))
 # evaluate in bounded, prefiltered arrays, score=0 rows cannot be admitted.
 floor=float(quant.min())/(1+.6*.5);arrs=[tuple(x[(a[2]>=floor)|(a[5]>0)] if j<7 else x for j,x in enumerate(a)) for a in arrs]
 for c in configs:
  ns=[];hs=[];ls=[]
  for a in arrs:
   ix,ds,ch,h,mp=grade(a,c);ns.append(len(ix));hs.append(int(h.sum()));ls.append(int((h&(a[8]>1)).sum()))
  n=sum(ns);h=sum(hs);rat=np.array(ns)/vol
  row=dict(**c,proposals=n,correct=h,precision=h/max(n,1),volume=n/vol.sum(),min_month=float(rat.min()),max_month=float(rat.max()),subsequent=sum(ls),counts=';'.join(map(str,ns)),hits=';'.join(map(str,hs)))
  row['safe']=bool(.95<=n/vol.sum()<=1.15 and rat.min()>=.85 and rat.max()<=1.25 and (parent_cap is None or n<=sum(parent_cap)))
  rows.append(row)
 d=pd.DataFrame(rows);d.to_csv(R/f'cal_{variant}.csv',index=False);safe=d[d.safe];strict=safe[(safe.min_month>=.95)&(safe.max_month<=1.15)];pool=strict if len(strict) else safe
 if not len(pool):pool=d[(d.volume>=.90)&(d.volume<=1.20)]
 if not len(pool):pool=d
 row=pool.sort_values(['correct','precision'],ascending=False).iloc[0].to_dict();row['strict_monthly']=bool(len(strict));print('cal',variant,len(d),row,flush=True);return {k:(int(row[k]) if k in ('cd','conflict') else float(row[k])) for k in ('threshold','ratio','cd','rearm','conflict')}|{'cal_safe':bool(row['safe']),'cal_strict':bool(row['strict_monthly'])}
def evaluate(model,selected):
 monthly=[];coh=[];qa=[]
 for variant,cfg in selected.items():
  for m in (range(5,10) if variant.startswith('coop') else range(1,10)):
   a=arrays(m,model,variant,False);t,f,v,d,r,ps,pdside,ref,leg=a;ix,ds,ch,h,mp=grade(a,cfg);n=len(ix);n0=int(h.sum());late=(ref[:,2]%60000>=30000)&(ref[:,2]%60000<45000)
   row=dict(name=variant,month=m,ledger=len(ref),proposals=n,correct=n0,recall=n0/len(ref),precision=n0/max(n,1),volume=n/len(ref),first=int((h&(leg==1)).sum()),subsequent=int((h&(leg>1)).sum()),late=int((h&late).sum()),new_channel_proposals=int((ch==0).sum()),new_channel_correct=int(((ch==0)&(mp>=0)).sum()))
   if m>=5:
    pd0=pd.read_csv(PAR/f'full_best_{m:02}.csv.gz');ph,_=match(pd0.fill_time_msc.to_numpy('i8'),pd0.side.to_numpy('i1'),ref);row.update(parent_proposals=len(pd0),parent_correct=int(ph.sum()),new=int((h&~ph).sum()),lost=int((ph&~h).sum()));
    old=pd.read_csv(P.parent/'LN_COOP/results'/f'target_matches_{m:02}.csv.gz');assert np.array_equal(old.target_id,ref[:,0]);union=old[['LN04_R1','LN12_R1','LN16','LN19','LN21','LN25']].to_numpy(bool).any(1);row['outside_six_union']=int((h&~union).sum())
   monthly.append(row)
   for lo,hi in [(0,5),(5,10),(10,20),(20,30),(30,45),(45,60)]:
    z=(ref[:,2]%60000>=lo*1000)&(ref[:,2]%60000<hi*1000);coh.append(dict(name=variant,month=m,phase=f'{lo}-{hi-1}',ledger=int(z.sum()),correct=int((h&z).sum()),proposals=int(((t[ix]%60000>=lo*1000)&(t[ix]%60000<hi*1000)).sum())))
   k=min(30000,len(t));px,sd,cc=admit(t[:k],v[:k],d[:k],r[:k],ps[:k],pdside[:k],cfg['threshold'],cfg['ratio'],cfg['cd'],cfg['rearm'],cfg['conflict']);assert np.array_equal(px,ix[ix<k]) and np.array_equal(sd,ds[ix<k]) and np.array_equal(cc,ch[ix<k]);qa.append(dict(name=variant,month=m,events=k,admissions=len(px)))
   if variant in ('blend','coop','direct','factor','renewal','marked'):
    out=pd.DataFrame(dict(decision_time_msc=t[ix],fill_time_msc=f[ix],side=ds,channel=ch,target_id=np.where(mp>=0,ref[np.maximum(mp,0),0],-1)));out.to_csv(R/f'{variant}_{m:02}.csv.gz',index=False)
   print('eval',row,flush=True)
 pd.DataFrame(monthly).to_csv(R/'monthly.csv',index=False);pd.DataFrame(coh).to_csv(R/'phase.csv',index=False);(R/'prefix_qa.json').write_text(json.dumps(qa,indent=2));
 df=pd.DataFrame(monthly);s=df.groupby('name').agg(proposals=('proposals','sum'),correct=('correct','sum'),ledger=('ledger','sum'),first=('first','sum'),subsequent=('subsequent','sum'),late=('late','sum'),min_volume=('volume','min'),max_volume=('volume','max'));s['recall']=s.correct/s.ledger;s['precision']=s.correct/s.proposals;s.to_csv(R/'summary.csv');q=df[df.month>=6].groupby('name').agg(proposals=('proposals','sum'),correct=('correct','sum'),ledger=('ledger','sum'),first=('first','sum'),subsequent=('subsequent','sum'),late=('late','sum'),new=('new','sum'),lost=('lost','sum'),outside_six_union=('outside_six_union','sum'),min_volume=('volume','min'),max_volume=('volume','max'));q['recall']=q.correct/q.ledger;q['precision']=q.correct/q.proposals;q.to_csv(R/'comparable_jun_sep.csv');print(s.to_string(),q.to_string(),sep='\n',flush=True)
if __name__=='__main__':
 model=fit_parent();selected={}
 for v in ['renewal','marked','direct','factor','blend','coop']:
  selected[v]=search(model,v,list(range(5,10) if v=='coop' else range(1,10)));(R/'selected.json').write_text(json.dumps(selected,indent=2))
 evaluate(model,selected)

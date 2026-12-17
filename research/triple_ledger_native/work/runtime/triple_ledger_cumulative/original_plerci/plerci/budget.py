"""Second cycle: role-specific latency-averaged actions, source-ledger loss budget, causal entry-cadence state.
No future entry fields are used as inference features. Prior-model continuation is a fixed-policy research target.
"""
from fit import *
SRC=pd.read_csv(V/'benchmark_comparison.csv',usecols=['policy','latency','cohort','basis','scope','period','key','gross_losing_usd','net_usd']).query("policy=='hft07_hft09' and latency==0 and cohort=='all_schedule' and basis=='observed_fills' and scope=='mapped_full' and period=='month'").set_index('key')
def roles(x):return np.where(np.isin(x,[0,5]),0,np.where(x==1,1,2)).astype('i1')
def features(m,a):
 q=qload(m);v=np.load(V/f'execution_{m:02}.npz');f=v['fill_ordinal'];t=np.ascontiguousarray(q['t'][f]);j=a['j'];now=np.ascontiguousarray(q['t'][j]);k=np.searchsorted(f,j,'left');# all prior scheduled entries, including rejected ones; never future requests
 out=[(k-np.searchsorted(t,now-w,'left')).astype('f4') for w in [1000,3000,7000,14000]]
 out.append(np.minimum(30,np.where(k>0,(now-t[np.maximum(k-1,0)])*.001,30)).astype('f4'))
 # future quantities ONLY offline targets
 end=np.searchsorted(t,now+7000,'right');future=np.clip(end-np.searchsorted(f,j,'right'),0,3);k2=np.searchsorted(f,j,'right');next3=(k2<len(f))&(t[np.minimum(k2,len(f)-1)]<=now+3000);next7=(k2<len(f))&(t[np.minimum(k2,len(f)-1)]<=now+7000)
 return np.column_stack([a['x'],a['geo'],*out]).astype('f4'),np.column_stack([next3,next7,future]).astype('f4')
def budget(m):
 v=np.load(V/f'execution_{m:02}.npz');c=v['hft07_hft09_0'][:,5]/100;t=SRC.loc[f'2026-{m:02}'];surplus=c.sum()-t.net_usd;gap=abs(np.minimum(c,0).sum())-abs(t.gross_losing_usd);return max(0.,surplus)/max(1.,gap),c.mean(),float(surplus),float(gap)
def next_policy_labels(b,prior):
 y=b['y'].copy();p=prior['pred'][:,0];assert np.array_equal(prior['j'],b['j']);ok=b['valid'].astype(bool);weight=float(prior['loss_weight']);stop=ok&(p[:,1]>0)&(p[:,0]+weight*p[:,1]>0);# future candidate is a prior fixed causal policy, not hindsight argmax
 ids=b['i'];n=len(ids);ix=np.arange(n,dtype='i8');future=np.minimum.accumulate(np.where(stop,ix,n)[::-1])[::-1];nx=np.r_[future[1:],n];use=(nx<n)&ok&(ids[np.minimum(nx,n-1)]==ids);y[use,3:6]=y[nx[use],:3];return y,int(use.sum())
def fit_budget(m,seq=False):
 tag='seq' if seq else 'budget';path=T/f'{tag}{m:02}.npz'
 if path.exists():return
 a,b=data(m),data(m-1);A,af=features(m,a);B,bf=features(m-1,b);valid=b['valid'].astype(bool);base=b['y'];y=base.copy();replacement=0
 if seq:
  prior=T/f'budget{m-1:02}.npz'
  if not prior.exists():raise RuntimeError('preceding independent policy required')
  y,replacement=next_policy_labels(b,dict(np.load(prior)))
 gain=(y[:,:3]-y[:,3:6]).mean(1);benefit=(np.minimum(y[:,:3],0)-np.minimum(y[:,3:6],0)).mean(1)
 hold=y[:,3:6];close=y[:,:3];dist=np.column_stack([base[:,6],base[:,7],(hold<0).mean(1),((close-hold)>0).mean(1),base[:,8],hold.mean(1),close.mean(1),(hold[:,:,None]<TH).mean(1),(close[:,:,None]<TH).mean(1),bf]).astype('f4');assert dist.shape[1]==34
 lossweight,rate,surplus,gap=budget(m-1);pred=np.zeros((len(a['j']),1,36),'f4');metrics=[]
 for role in range(3):
  for side in range(2):
   tr=valid&(roles(b['typ'])==role)&(b['x'][:,16]==side);te=(roles(a['typ'])==role)&(a['x'][:,16]==side);ids=b['i'][tr];w=1/np.bincount(ids)[ids];w*=len(w)/w.sum();X=B[tr];Z=A[te];prefix=f'{tag}_m{m:02}_r{role}_s{side}'
   assert len(X)>100 and len(Z)>0
   for col,target in enumerate([gain,benefit]):
    model=lgb_fit(X,target[tr],w,rounds=30);model.save_model(str(D/f'{prefix}_head{col}.txt'));pred[te,0,col]=model.predict(Z,num_threads=3).astype('f4')
   # Joint partitions combine ordered destructive risk, mean loss and opportunity arrival.
   risk=base[:,6]+np.maximum(0,-hold.mean(1))*.25+bf[:,1]*.1
   model=lgb_fit(X,risk[tr],w,rounds=12);model.save_model(str(D/f'{prefix}_partition.txt'));lt=model.predict(X,pred_leaf=True,num_threads=3);le=model.predict(Z,pred_leaf=True,num_threads=3);dt=dist[tr];mu=np.average(dt,axis=0,weights=w);pr=np.zeros((len(Z),dt.shape[1]),'f4');tabs={}
   for r in range(lt.shape[1]):
    idx=lt[:,r].astype('i4');ix=le[:,r].astype('i4');n=max(idx.max(),ix.max())+1;count=np.bincount(idx,weights=w,minlength=n);tab=np.column_stack([(np.bincount(idx,weights=w*dt[:,z],minlength=n)+20*mu[z])/(count+20) for z in range(dt.shape[1])]).astype('f4');pr+=tab[ix]/lt.shape[1];tabs[str(r)]=tab
   pred[te,0,2:]=pr;np.savez_compressed(D/f'{prefix}_leaf.npz',**tabs)
   sel=te&a['valid'].astype(bool);yy=a['y'][sel];P=pred[sel,0];dg=(yy[:,:3]-yy[:,3:6]).mean(1);bl=(np.minimum(yy[:,:3],0)-np.minimum(yy[:,3:6],0)).mean(1);metrics.append(dict(month=m,design=tag,role=role,side=side,train=len(X),valid=int(sel.sum()),gain_mae=np.abs(P[:,0]-dg).mean(),gain_bias=(P[:,0]-dg).mean(),loss_benefit_mae=np.abs(P[:,1]-bl).mean(),destructive_brier=((P[:,2]-yy[:,6])**2).mean(),next7_brier=((P[:,34]-af[sel,1])**2).mean(),cash_gate=int(((P[:,0]>0)&(P[:,1]>0)).sum()),budget_gate=int(((P[:,1]>0)&(P[:,0]+lossweight*P[:,1]>0)).sum()),loss_weight=lossweight,prior_surplus=surplus,prior_gap=gap,prior_policy_wait_replaced=replacement))
   print('ROLE',tag,m,role,side,len(X),len(Z),flush=True)
 assert np.all(np.diff(pred[:,0,9:21],axis=1)>=-1e-6) and np.all(np.diff(pred[:,0,21:33],axis=1)>=-1e-6)
 atomic(path,off=a['off'],j=a['j'],typ=a['typ'],pred=pred,prior_mean=np.array(rate),loss_weight=np.array(lossweight));pd.DataFrame(metrics).to_csv(D/f'{tag}_cal_{m:02}.csv',index=False);print('DONE',tag,m,lossweight,replacement,flush=True)
if __name__=='__main__':
 for m in map(int,sys.argv[2:]):fit_budget(m,seq=sys.argv[1]=='seq')

"""Causal diagnostic shadow learning on the original complete native callback stream.
No original independent monthly bank is fitted from a prefix. New additive
online state is research-only and never changes the inherited route.
"""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
from bridge import *
from shard import digest
import sys,json,hashlib,time
D=Path(__file__).resolve().parent;W=D.parent
R=np.dtype([('tid','<i8'),('book','<i1'),('side','<i1'),('fill','<i8'),('exit','<i8'),('ready','<i8'),('cash','<i8'),('elapsed_ms','<i8'),('observed','<i8')])
def load(path):
 j=json.load(open(path/'offers/shards.json'));z={}
 for s in j['shards']:
  with np.load(path/'offers'/s['name'],allow_pickle=False) as r:
   assert digest(dict(r))==s['sha256_arrays']
   for k in r.files:z.setdefault(k,[]).append(r[k])
 return {k:np.concatenate(v) for k,v in z.items()}
def native_context(z):
 # Exact all numeric payload coordinates from each native block, with stable compressive
 # pointwise transform; identities only serve recency/chronology, not memorized IDs.
 out=[];names={}
 d=z['meta'][:,1];t=z['meta'][:,2]
 for name,a in z.items():
  if name=='meta':
   hour=t/3600000%24;v=np.column_stack([np.sin(hour*2*np.pi/24),np.cos(hour*2*np.pi/24),a[:,3:]])
  else:
   v=a.astype('f4').copy()
   if name=='r99_pre':v=np.where(a>=0,np.clip(a-t[:,None,None,None],-1e9,1e9),-1).astype('f4')
   for key,ix in [('publication',3),('pair',9),('calibration',8)]:
    if name==key:
     h=a[...,ix];v[...,ix]=np.where(h>=0,d.reshape((-1,)+(1,)*(h.ndim-1))-h,-1)
   v=v.reshape(len(v),-1)
  # Equal block energy, every column included. Preserve source availability mask.
  v=np.arcsinh(v.astype('f4'));v=v.reshape(len(v),-1)
  v/=np.sqrt(v.shape[1])
  names[name]=v.shape[1];out.append(v)
 return np.ascontiguousarray(np.concatenate(out,axis=1),'f4'),names
def weights(F,i,past,clock):
 dist=np.sum((F[past]-F[i])**2,axis=1);base=max(float(np.median(dist)),1e-5)
 # Bounded responsive and slower evidence carry; no inherited cutoff modified.
 age=clock[i]-clock[past];assert (age>0).all()
 w=np.exp(-dist/base)*(.5*np.exp(-age/120000)+.5*np.exp(-age/1800000)+.05)
 return w/max(w.max(),1e-12)
def actual_prediction(records,past,w):
 result=np.empty((2,2));wc=w.sum()
 for side in (0,1):
  a=records[past,side];ok=np.isfinite(a);v=w[ok];x=a[ok]
  # Censored opposite side never treated as negative.
  result[side]=[(v@(x>0)+2)/(v.sum()+4),(v@np.tanh(x/300))/(v.sum()+4)]
 return result
def vector(A,pr):
 # side-specific actual, profit target and loss/recovery publications plus
 # all six directed reciprocal interaction blocks. Fit predictive residual,
 # not a fixed profit-minus-loss score. Actual values genuinely observed.
 side=[]
 for s in (0,1):
  a=A[s];p=pr[s,:,1];l=pr[s,:,[0,2]].reshape(-1)
  B=(a,p,l);f=list(B)
  for recv in range(3):
   for src in range(3):
    if recv!=src:f.append(np.outer(B[recv],B[src]).ravel())
  side.append(np.concatenate(f))
 return np.r_[1,side[0],side[1],side[0]-side[1]]
class Online:
 """Earlier out-of-fit cooperative forecasts -> matured pair direction.
 Cross-book interactions trained with regularized online logistic gradient.
 No parent decision authority."""
 def __init__(self):self.w=None;self.n=0
 def predict(self,x):
  if self.w is None:self.w=np.zeros(len(x))
  return float(1/(1+np.exp(-np.clip(self.w@x,-25,25))))
 def update(self,x,y):
  p=self.predict(x);self.n+=1;eta=.3/np.sqrt(self.n)
  self.w=(1-eta*.02)*self.w+eta*(y-p)*x/(1+np.dot(x,x)/len(x))
def execute(path,out):
 z=load(path);meta=z['meta'];F,blocks=native_context(z);n=len(meta);qfull=np.memmap(W/'runtime/tl_range05_scratch/raw/month01.bin',Q,'r')
 receipt=json.load(open(path/'progress.json'));front=int(receipt['received_quotes']);q=qfull[:front]
 d=meta[:,1];clock=meta[:,2];base=meta[:,6];assert np.array_equal(meta[:,0],np.arange(n));assert (np.diff(d)>0).all();assert np.array_equal(q['t'][d],clock)
 r=np.fromfile(path/'matured_dollar_time.bin',R);assert (r['ready']<r['observed']).all() and (r['observed']<front).all();assert len(r)==receipt['matured_dollar_time_records']
 pair={};act=np.full((n,2),np.nan);act_obs=np.full((n,2),np.iinfo('i8').max,'i8')
 for row in r:
  i=int(row['tid'])//2;assert 0<=i<n and int(row['fill'])==d[i]+1
  book,s=int(row['book']),int(row['side'])
  if book==0:act[i,s]=row['cash'];act_obs[i,s]=int(row['observed'])
  else:pair.setdefault(i,{})[book,s]=row
 ids=np.array([i for i,p in sorted(pair.items()) if len(p)==4],'i8')
 f=d[ids]+1;st,peak,trough,flag,valid,ready=labels(q,f)
 # native maturity equals source-true 32-second witness; not inferred future labels.
 observed=np.array([max(int(v['observed']) for v in pair[i].values()) for i in ids],'i8')
 assert (ready[valid]<observed[valid]).all()
 ids=ids[valid];st=st[valid];flag=flag[valid];peak=peak[valid];trough=trough[valid];observed=observed[valid]
 for j,i in enumerate(ids):
  # Virtual per-book target extrema remain independent from actual settlement.
  for s in (0,1):
   assert int(pair[i][2,s]['cash'])==trough[j,s]
   assert int(pair[i][1,s]['cash'])>=peak[j,s]
 C=context(q,d);index={i:j for j,i in enumerate(ids)}
 # predictions at every issue; update only earlier genuine native observation deliveries.
 methods=['physical','empirical','diffusion_bridge','jump_bridge','adaptive_cooperative']
 P=np.full((n,2,5,3,3),np.nan,'f4');choose=np.tile(base[:,None],(1,4));probs=np.full((n,3),np.nan,'f4')
 live=[Online(),Online(),Online()];X={};trained=set();rr=[];started=time.monotonic()
 for i in range(n):
  past=np.flatnonzero(observed<d[i])
  # Each earlier forecast's own outcome is eligible only after native observation delivery.
  for j in past:
   a=int(ids[j])
   if a in trained or a not in X:continue
   trained.add(a)
   if peak[j].max()<150 or peak[j,0]==peak[j,1]:continue
   y=int(peak[j,1]>peak[j,0])
   for k in range(3):live[k].update(X[a][k],y)
  eligible=ids[past];w=weights(F,i,eligible,clock) if len(past) else np.empty(0)
  act_i=act.copy();act_i[act_obs>=d[i]]=np.nan
  actual=actual_prediction(act_i,eligible,w) if len(past) else np.tile([.5,0.],(2,1))
  for s in (0,1):
   a,K=kernel(C[i],s,False);a2,K2=kernel(C[i],s,True);phy=events(a,K)
   if len(past)<8:
    direct=phy;pd=phy;pj=events(a2,K2)
   else:
    direct=empirical(flag[past,s],w,phy)
    target=marginals(st[past,s],w,marginal_reference(a,K),12)
    Kd,e,its=solve_dual(a,K,target);Kj,e2,its2=solve_dual(a2,K2,target)
    rr.extend([(i,s,0,e,its),(i,s,1,e2,its2)])
    pd=events(a,Kd) if e<2e-6 else direct;pj=events(a2,Kj) if e2<2e-6 else direct
   P[i,s]=[phy,direct,pd,pj,(pj+direct)/2]
  X[i]=[vector(actual,P[i,:,k]) for k in (1,2,4)]
  for k in range(3):
   probs[i,k]=live[k].predict(X[i][k])
   # Parent remains selected until there is genuine out-of-fit training.
   if live[k].n>=8:choose[i,k+1]=int(probs[i,k]>.5)
  if i%50==0:print('OFFER',i,'matured_pairs',len(past),'online_updates',[x.n for x in live],flush=True)
 # Score ALL completed paired origins, no reduced frequency to inflate accuracy.
 y=truth(flag);brier=((P[ids]-y[:,:,None])**2).mean((0,1,3,4))
 compare=[]
 selected=base[ids]>=0;ii=np.flatnonzero(selected);ix=ids[ii]
 for k,name in enumerate(['inherited_parent','direct_reciprocal','diffusion_reciprocal','jump_reciprocal']):
  side=choose[ix,k];assert np.isin(side,[0,1]).all()
  row=np.arange(len(ix));pp=peak[ii];win=pp[row,side];ref=pp[row,base[ix]];hi=pp.max(1)
  relevant=(hi>=150)&(pp[:,0]!=pp[:,1]);correct=(win==hi)&relevant;ref_correct=(ref==hi)&relevant
  horizons=[]
  for t in (5,15,30):
   a=st[ii,:,np.flatnonzero(T==t)[0]];got=a[row,side];parent=a[row,base[ix]];better=(a[:,0]!=a[:,1])
   horizons.append(dict(seconds=t,eligible=int(better.sum()),correct=int(((got==a.max(1))&better).sum()),parent_correct=int(((parent==a.max(1))&better).sum())))
  compare.append(dict(method=name,matched=int(len(ix)),eligible_unique_zone=int(relevant.sum()),correct=int(correct.sum()),rescue=int((correct&~ref_correct).sum()),damage=int((~correct&ref_correct).sum()),switches=int((side!=base[ix]).sum()),target150=int((win>=150).sum()),target300=int((win>=300).sum()),target500=int((win>=500).sum()),virtual_zone_cents=int(win.sum()),horizons=horizons))
 result=dict(frontier=front,offers=n,paired=len(ids),actual_rows=int(np.isfinite(act).sum()),blocks=blocks,features=F.shape[1],probability_methods=methods,brier=brier.tolist(),comparisons=compare,solves=len(rr),converged=sum(x[3]<2e-6 for x in rr),updates=[x.n for x in live],elapsed_s=time.monotonic()-started,formal_month_fit=False,shadow_online_training=True,authority_changed=False,scope='native prefix, matched virtual opportunity research only; unqualified')
 out.mkdir(exist_ok=True,parents=True);(out/'result.json').write_text(json.dumps(result,indent=2))
 np.savez_compressed(out/'predictions.npz',meta=meta,ids=ids,observed=observed,truth=y,peak=peak,trough=trough,stage=st,pred=P,choose=choose,probabilities=probs,actual=act,solver=np.array(rr),weights=np.stack([x.w for x in live]))
 print(json.dumps(result),flush=True)
if __name__=='__main__':execute(Path(sys.argv[1]),Path(sys.argv[2]))

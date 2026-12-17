"""Prior-day matured shadow-research calibration, not a claimed live-account dual ledger.
No same-day or unmatured shadow outcomes. Group by parent trade, specialize by BUY/SELL and profit role.
Separate selected-simulation actual receipts and positive-only corrective episode evidence for future research.
"""
from model import *
from functools import lru_cache
class Local:
 def __init__(self,t,stage):
  self.t=t.copy();self.stage=stage;fs=F2 if stage==2 else F1;self.X=t[fs].to_numpy('f8');self.Y=t[HEADS].to_numpy('f8');self.groups=t.month.to_numpy('i8')*10000000+t.first_id.to_numpy('i8');self.days=t.first_ms.to_numpy('i8')//86400000;self.di=DIST+([AF,AF+1] if stage==2 else []);X=self.X[:,self.di];self.c=np.median(X,axis=0);self.s=np.maximum(np.quantile(X,.75,axis=0)-np.quantile(X,.25,axis=0),np.maximum(np.std(X,axis=0)*.2,.05));self.Z=(X-self.c)/self.s
 def estimate(self,x):
  # Match side and whether a positive formation has been established. Parent identities are for support counting, not features.
  ix=np.flatnonzero((self.X[:,0]==x[0])&((self.X[:,3]>0)==(x[3]>0)));v=(x[self.di]-self.c)/self.s
  d=np.mean(np.minimum((self.Z[ix]-v)**2,100),axis=1);order=ix[np.argsort(d,kind='stable')];_,first=np.unique(self.groups[order],return_index=True);ids=order[np.sort(first)[:32]]
  if len(ids)<16:return None
  y=self.Y[ids];ds=self.days[ids];nd=len(np.unique(ds));
  if nd<4:return None
  v=np.array([y[ds==j,7].mean() for j in np.unique(ds)]);lb=float(v.mean()-tdist.ppf(.9,nd-1)*v.std(ddof=1)/np.sqrt(nd));return y.mean(0),lb,len(ids),nd
class Adaptive:
 def __init__(self):
  self.data={};self.cache={};self.audit=[]
  for h,scopes4,scopes5 in [(120000,['archive','dense','day'],['archive']),(300000,['archive','dense_active','day'],['day'])]:
   a=tables(4,h,scopes4);b=tables(5,h,scopes5);self.data[1,h]=pd.concat([paired(a,1),paired(b,1)],ignore_index=True)
   if h==300000:self.data[2,h]=pd.concat([paired(a,2),paired(b,2)],ignore_index=True)
 def prep(self,day,stage,h,arm):
  key=(day,stage,h,arm)
  if key not in self.cache:
   t=self.data[stage,h];t=t[(t.arm==arm)&(t.maturity<day)].copy();assert len(t) and t.maturity.max()<day
   self.cache[key]=Local(t,stage);self.audit.append(dict(cutoff=day,stage=stage,horizon=h,arm=arm,training=len(t),may_rows=int((t.month==5).sum()),distinct_parent_trades=t[['month','first_id']].drop_duplicates().shape[0],latest_maturity=int(t.maturity.max())))
  return self.cache[key]
 def choose(self,x,day,kind,stage=0,first=None,prior=0):
  if stage and (kind!='adaptive_joint' or first is None or x[34]-first[34]>=300):return 0
  names=[300000] if stage else ([120000,300000] if kind=='adaptive_joint' else [120000]);xx=np.r_[x,prior,x[34]-first[34]] if stage else x;best=0;score=0.
  for arm in [1,2]:
   e=[self.prep(day,stage+1,h,arm).estimate(xx) for h in names]
   def ok(z):
    if z is None:return False
    p,lb,n,nd=z;return lb>0 and p[7]>0 and p[2]>=-1e-10 and p[3]>=-1e-10 and p[5]<=1e-10 and p[6]<=1e-10
   if not all(ok(z) for z in e):continue
   v=min(z[0][7] for z in e)
   if v>score:score=v;best=arm
  return best

def roll():
 a=tables(5,120000,['archive']);b=a[(a.a0==0)&(a.a1==0)].sort_values(['first_ms','start','latency']);arms=a[a.a1==0].set_index(['start','latency','a0']);A=Adaptive();results=[];feedback=[]
 for kind in ['adaptive','adaptive_joint']:
  for r in b.to_dict('records'):
   day=int(r['first_ms']//86400000*86400000);x=np.array([r[k] for k in F1]);act=A.choose(x,day,kind);q=arms.loc[(r['start'],r['latency'],act)];results.append(dict(month=5,kind=kind,start=int(r['start']),latency=int(r['latency']),first_id=int(r['first_id']),decision_ms=int(r['first_ms']),cutoff=day,maturity=int(q.maturity),action=act,**{k:float(q[k]) for k in HEADS},closed=int(q.closed)))
   # These are experimental simulated selected outcomes and positive-only alternatives, never current decision inputs.
   for other in [0,1,2]:
    if other==act:continue
    v=arms.loc[(r['start'],r['latency'],other)];mature=max(int(v.maturity),int(q.maturity));assert mature>=r['first_ms'];eligible=v.net>max(0,q.net)+1e-8 and v.min_equity>=q.min_equity-1e-8 and v.access>=q.access and v.late<=q.late and v.restored>=q.restored
    if eligible:feedback.append(dict(kind=kind,start=int(r['start']),latency=int(r['latency']),decision_ms=int(r['first_ms']),maturity=mature,actual_action=act,alternative=other,actual_net=q.net,alternative_net=v.net,positive_advantage=v.net-q.net,actual_min_equity=q.min_equity,alternative_min_equity=v.min_equity))
  print('ROLL',kind,len(results),flush=True)
 save(D/'adaptive_short_routes.csv',results);save(D/'adaptive_positive_shadow.csv',feedback);save(D/'adaptive_maturity_audit.csv',A.audit)

def full(m,kind):
 a=Replay(m);A=Adaptive();rows=[];path=D/f'daily_{m:02}_{kind}.csv';rows=pd.read_csv(path).to_dict('records') if path.exists() else [];done={(r['key'],int(r['latency'])) for r in rows};prior=pd.read_csv(E/f'full_{m:02}_6.csv').query("period=='day'").set_index(['key','latency']);
 for typ,lo,hi in a.cohorts:
  if typ!='day':continue
  key=a.dates[lo];day=int(a.times[a.f[lo]]//86400000*86400000)
  for lat in LATS:
   if (key,lat) in done:continue
   base,br,bv=a.branch(lo,hi,lat);old=prior.loc[(key,lat)];assert abs(br['net']-old.net)<1e-6 and br['closed']==old.closed and abs(br['min_equity']-old.min_equity)<1e-6 and br['late']==old.late and br['cliff_actions']==old.cliff_actions
   state={'first':None,'act':0};errors=[]
   def cb(ptr,n,stage):
    try:
     x=np.ctypeslib.as_array(ptr,shape=(n,)).copy();z=A.choose(x,day,kind,stage,state['first'],state['act']);
     if stage==0:state.update(first=x,act=z)
     return z
    except Exception as exc:errors.append(repr(exc));return 0
   if not len(bv):o,r,v=base,br,bv
   else:o,r,v=a.branch(lo,hi,lat,callback=cb)
   assert not errors,errors
   if len(bv):assert np.array_equal(bv[0,:3],v[0,:3]) and np.array_equal(bv[0,4:],v[0,4:]);a.prefixcheck(o,base,lo,int(bv[0,1]))
   changed=int((o!=base).any(1).sum());rows.append(dict(month=m,key=key,period=typ,latency=lat,kind=kind,proposal_count=len(v),first_action=int(v[0,3]) if len(v) else 0,second_action=int(v[1,3]) if len(v)>1 else 0,changed=changed,net_base=br['net'],equity_base=br['min_equity'],late_base=br['late'],**r));save(path,rows)
 save(D/f'adaptive_maturity_{m:02}_{kind}.csv',A.audit);print('DAILY',m,kind,len(rows),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='roll':roll()
 else:full(int(sys.argv[2]),sys.argv[3])

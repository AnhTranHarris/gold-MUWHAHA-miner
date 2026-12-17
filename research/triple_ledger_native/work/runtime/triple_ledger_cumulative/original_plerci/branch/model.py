"""Action-conditioned paired value models. Fit April only, evaluate May onward.
Latency assignment, future outcomes, absolute ordinals and IDs are never features.
Model X: observed proposal state. Model Z: second proposal state + prior chosen action + elapsed since first proposal.
"""
from action import *
import json, lightgbm as lgb
from scipy.stats import t as tdist
HEADS=['net','gross_loss','min_equity','access','restored','negative','late','utility']
# Additional utility uses inherited reserve utility, not a new arbitrary cash-loss budget.
def util(x):return np.where(x>=0,np.log1p(np.maximum(x,0)),x)
KEY=['month','start','latency','horizon','a0','a1']
F1=FEATURES;F2=[f'z{i}' for i in range(AF)]+['prior_action','elapsed']
# Distance is based on causal structural and capital variables. Price level and absolute time are excluded.
DIST=[0,1,2,3,4,5,7,8,10,11,12,13,14,16,18,21,24,28,29,30,31,32,38,39]

def tables(m,h,scopes):
 parts=[]
 for scope in scopes:
  p=D/f'atlas_{m:02}_{scope}_{h}_{int(h==300000)}.csv'
  if p.exists():parts.append(pd.read_csv(p))
 a=pd.concat(parts,ignore_index=True);a=a[(a.resolved==1)&(a.active==1)].copy();a['utility']=util(a.terminal_reserve.to_numpy());assert not a.empty
 # Multiple overlapping rolling starts/latencies may name the same context; deduplicate exact repeated start/stress/action.
 dup=a[a.duplicated(KEY,keep=False)];
 if len(dup):
  err=dup.groupby(KEY)[HEADS].agg(lambda v:float(v.max()-v.min())).abs().max().max();assert err<1e-7,err
 a=a.drop_duplicates(KEY).copy();return a

def paired(a,stage):
 k=['month','start','latency','horizon']+(['a0'] if stage==2 else []);result=[]
 b=a[(a.a1==0)&((a.a0==0) if stage==1 else (a.second==1))].set_index(k)
 for arm in [1,2]:
  d=a[((a.a0==arm)&(a.a1==0)) if stage==1 else (a.a1==arm)].set_index(k);bb=b.loc[d.index];assert d.index.equals(bb.index)
  f=F1 if stage==1 else F2[:-2];assert np.allclose(d[f],bb[f],atol=1e-8)
  z=d[HEADS]-bb[HEADS];z['maturity']=np.maximum(d.maturity,bb.maturity);z['first_id']=d.first_id;z['first_ms']=d.first_ms;z['arm']=arm
  for c in f:z[c]=d[c]
  if stage==2:z['prior_action']=d.index.get_level_values('a0').astype(int);z['elapsed']=d.z34-d.x34
  result.append(z.reset_index())
 return pd.concat(result,ignore_index=True)

def fit():
 cut=int(R.qload(5)['t'][0]);trainsets={}
 for h,scopes in [(120000,['archive','dense','day']),(300000,['archive','dense_active','day'])]:
  a=tables(4,h,scopes);trainsets[f'first{h}']=paired(a,1)
  if h==300000:trainsets['second300000']=paired(a,2)
 report=[];meta={};base=dict(verbosity=-1,num_threads=2,num_leaves=7,max_depth=3,min_data_in_leaf=25,learning_rate=.055,lambda_l2=8,force_col_wise=True,deterministic=True,seed=19,max_bin=63,objective='regression')
 for name,tr in trainsets.items():
  tr=tr[tr.maturity<cut].copy();fs=F2 if name.startswith('second') else F1;meta[name]={};
  for arm in [1,2]:
   t=tr[tr.arm==arm].copy();X=t[fs].to_numpy('f4');Y=t[HEADS].to_numpy('f8');g=t.first_id.to_numpy('i8');days=(t.first_ms.to_numpy('i8')//86400000);w=(1/t.groupby('first_id').first_id.transform('size')).to_numpy();w=w/w.mean();store={}
   for i,k in enumerate(HEADS):
    y=Y[:,i];mean=float(np.average(y,weights=w));
    if np.std(y)<1e-10:store[k]={'constant':mean,'mean':mean}
    else:
     model=lgb.train(base,lgb.Dataset(X,label=y,weight=w),num_boost_round=36);p=f'{name}_{arm}_{k}.txt';model.save_model(str(D/p));store[k]={'file':p,'mean':mean}
    report.append(dict(model=name,arm=arm,head=k,observations=len(t),distinct_parent_trades=len(np.unique(g)),distinct_days=len(np.unique(days)),weighted_mean=mean,positive=int((y>0).sum()),negative=int((y<0).sum())))
   p=f'{name}_{arm}_support.npz';np.savez_compressed(D/p,X=X,Y=Y,group=g,day=days);meta[name][str(arm)]={'heads':store,'support':p,'features':fs}
 (D/'model_manifest.json').write_text(json.dumps(meta,indent=2));save(D/'fit_summary.csv',report)
 print('FIT',len(report),'heads',flush=True)

class Model:
 def __init__(self):
  self.models={};meta=json.loads((D/'model_manifest.json').read_text())
  for name,arms in meta.items():
   self.models[name]={}
   for arm,store in arms.items():
    m={k:lgb.Booster(model_file=str(D/v['file'])) if 'file'in v else v['constant'] for k,v in store['heads'].items()};means=np.array([store['heads'][k]['mean'] for k in HEADS]);r=dict(np.load(D/store['support']));di=DIST+([AF,AF+1] if name.startswith('second') else []);X=r['X'][:,di].astype('f8');center=np.median(X,axis=0);scale=np.quantile(X,.75,axis=0)-np.quantile(X,.25,axis=0);scale=np.maximum(scale,np.maximum(np.std(X,axis=0)*.2,.05));Z=(X-center)/scale;self.models[name][int(arm)]=(m,means,r,di,center,scale,Z)
 def predictions(self,name,arm,X):
  m,means,*_=self.models[name][arm];return np.column_stack([np.full(len(X),v) if isinstance(v,float) else v.predict(X,num_threads=1) for v in m.values()])
 def local(self,name,arm,x):
  _,_,r,di,c,s,Z=self.models[name][arm];v=(x[di]-c)/s;dist=np.mean(np.minimum((Z-v)**2,100),axis=1);order=np.argsort(dist,kind='stable');_,first=np.unique(r['group'][order],return_index=True);ids=order[np.sort(first)[:24]];y=r['Y'][ids];day=r['day'][ids];avg=y.mean(0);u=y[:,7];dvals=np.array([u[day==d].mean() for d in np.unique(day)]);nd=len(dvals);lower=float(dvals.mean()-tdist.ppf(.9,nd-1)*dvals.std(ddof=1)/np.sqrt(nd)) if nd>=4 else -np.inf
  return avg,lower,len(ids),nd
 def decision(self,x,kind,stage=0,first=None,first_action=0):
  if stage==1 and (kind!='joint' or first is None or x[34]-first[34]>=300):return 0
  names=['second300000'] if stage else (['first120000','first300000'] if kind=='joint' else ['first120000'])
  xx=np.r_[x,float(first_action),x[34]-first[34]] if stage else x
  best=0;bestval=0.
  for arm in (1,2):
   pred=[self.predictions(n,arm,xx.reshape(1,-1))[0] for n in names]
   # Net, min equity, access, negative episodes and deadline risk are separate, not fungible.
   def qualifies(p):return p[2]>=-1e-10 and p[3]>=-1e-10 and p[5]<=1e-10 and p[6]<=1e-10 and (p[0]>0 if kind=='direct' else p[7]>0)
   if not all(qualifies(p) for p in pred):continue
   if kind=='joint':
    loc=[self.local(n,arm,xx) for n in names];
    if not all(z[1]>0 and z[2]>=16 and qualifies(z[0]) for z in loc):continue
   score=min(p[0] if kind=='direct' else p[7] for p in pred)
   if score>bestval:bestval=score;best=arm
  return best

def forecast():
 a=tables(5,120000,['archive']);test=paired(a,1);model=Model();out=[];metrics=[];records=[]
 for arm in [1,2]:
  t=test[test.arm==arm].copy();X=t[F1].to_numpy('f4');Y=t[HEADS].to_numpy();p=model.predictions('first120000',arm,X);means=model.models['first120000'][arm][1];
  for i,k in enumerate(HEADS):metrics.append(dict(arm=arm,head=k,n=len(t),actual_mean=Y[:,i].mean(),model_mean=p[:,i].mean(),mae=np.abs(Y[:,i]-p[:,i]).mean(),empirical_mae=np.abs(Y[:,i]-means[i]).mean()))
  for i,k in enumerate(HEADS):t['pred_'+k]=p[:,i]
  out.append(t)
 save(D/'forecast_comparison.csv',metrics);pred=pd.concat(out,ignore_index=True);pred.to_csv(D/'forward_prediction.csv',index=False)
 b=a[(a.a0==0)&(a.a1==0)].copy();index=['start','latency'];arms=a[a.a1==0].set_index(index+['a0']);contexts=b[F1].to_numpy('f8');
 # Vectorized inference: evaluate each serialized head only once per full population.
 mats={n:{arm:model.predictions(n,arm,contexts.astype('f4')) for arm in [1,2]} for n in ['first120000','first300000']}
 for kind in ['control','defer','veto','direct','utility','joint']:
  if kind in ('control','defer','veto'):choices=np.full(len(b),{'control':0,'defer':1,'veto':2}[kind],'i4')
  else:
   names=['first120000','first300000'] if kind=='joint' else ['first120000'];choices=np.zeros(len(b),'i4');best=np.zeros(len(b))
   for arm in [1,2]:
    ix=0 if kind=='direct' else 7;ps=[mats[n][arm] for n in names];score=np.minimum.reduce([p[:,ix] for p in ps]);good=np.logical_and.reduce([(p[:,2]>=-1e-10)&(p[:,3]>=-1e-10)&(p[:,5]<=1e-10)&(p[:,6]<=1e-10)&(p[:,ix]>0) for p in ps])&(score>best)
    if kind=='joint':
     for i in np.flatnonzero(good):
      ls=[model.local(n,arm,contexts[i]) for n in names];good[i]=all(z[1]>0 and z[2]>=16 and z[0][2]>=-1e-10 and z[0][3]>=-1e-10 and z[0][5]<=1e-10 and z[0][6]<=1e-10 and z[0][7]>0 for z in ls)
    choices[good]=arm;best[good]=score[good]
  for r,chosen in zip(b.to_dict('records'),choices):
   q=arms.loc[(r['start'],r['latency'],chosen)];records.append(dict(month=5,start=int(r['start']),latency=int(r['latency']),first_id=int(r['first_id']),kind=kind,action=chosen,**{k:float(q[k]) for k in HEADS},closed=int(q.closed)))
 save(D/'forward_short_routes.csv',records);print('FORECAST',len(b),flush=True)

def daily(m,kind):
 a=Replay(m);model=Model();path=D/f'daily_{m:02}_{kind}.csv';rows=pd.read_csv(path).to_dict('records') if path.exists() else [];done={(r['key'],int(r['latency'])) for r in rows};prior=pd.read_csv(E/f'full_{m:02}_6.csv').query("period=='day'").set_index(['key','latency']);
 for typ,lo,hi in a.cohorts:
  if typ!='day':continue
  key=a.dates[lo]
  for lat in LATS:
   if (key,lat) in done:continue
   base,br,bv=a.branch(lo,hi,lat);old=prior.loc[(key,lat)];assert abs(br['net']-old.net)<1e-6 and br['closed']==old.closed and abs(br['min_equity']-old.min_equity)<1e-6 and br['late']==old.late and br['cliff_actions']==old.cliff_actions
   state={'first':None,'act':0};errors=[]
   def cb(ptr,n,stage):
    try:
     x=np.ctypeslib.as_array(ptr,shape=(n,)).copy();z=model.decision(x,kind,stage,state['first'],state['act']);
     if stage==0:state.update(first=x,act=z)
     return z
    except Exception as exc:errors.append(repr(exc));return 0
   if not len(bv):o,r,v=base,br,bv
   elif kind=='defer':o,r,v=a.branch(lo,hi,lat,1,0)
   elif kind=='veto':o,r,v=a.branch(lo,hi,lat,2,0)
   else:o,r,v=a.branch(lo,hi,lat,callback=cb)
   assert not errors,errors
   if len(bv):assert np.array_equal(bv[0,:3],v[0,:3]) and np.array_equal(bv[0,4:],v[0,4:]);a.prefixcheck(o,base,lo,int(bv[0,1]))
   changed=int((o!=base).any(1).sum());rows.append(dict(month=m,key=key,period=typ,latency=lat,kind=kind,proposal_count=len(v),first_action=int(v[0,3]) if len(v) else 0,second_action=int(v[1,3]) if len(v)>1 else 0,changed=changed,net_base=br['net'],equity_base=br['min_equity'],late_base=br['late'],**r));save(path,rows)
 print('DAILY',m,kind,len(rows),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='fit':fit()
 elif sys.argv[1]=='forecast':forecast()
 else:daily(int(sys.argv[2]),sys.argv[3])

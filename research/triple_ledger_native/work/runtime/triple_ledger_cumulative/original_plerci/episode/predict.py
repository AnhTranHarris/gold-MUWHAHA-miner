"""Outcome models for whole account episodes. No current-month labels, side oracle, assigned delay, or future opportunity features as inputs."""
from episode import *
import lightgbm as lgb
from sklearn.dummy import DummyRegressor
from sklearn.metrics import mean_absolute_error
import json
ARMS=[5,6,7]
METRICS=['net','min_equity','access','restored','closed','gross_loss','late','negative']
KEY=['start','horizon','latency']
# One row per distinct account start and horizon: four execution stresses jointly averaged.
def labels(m):
 a=pd.read_csv(D/f'episodes_{m:02}.csv');q=R.qload(m);t=np.ascontiguousarray(q['t']);
 a=a[a.resolved==1].copy();size=a.groupby(KEY).mode.transform('size') if False else a.groupby(KEY)['mode'].transform('size');a=a[size==4].copy();assert not a.duplicated(KEY+['mode']).any()
 a['common_maturity']=a.groupby(KEY).mature.transform('max');j=np.maximum(0,np.searchsorted(t,a.common_maturity,'right')-1);need=(q['a'][j]/50.+q['a'][j]-q['b'][j]+2)/100.;a['terminal_reserve']=a.ending_balance-need;buf=float(np.load(R.PARENT/f'next{m:02}.npz')['gap_buffer']);a['access']=(a.terminal_reserve>=0).astype(int);a['restored']=(a.terminal_reserve>=buf).astype(int);a['negative']=(a.net<0).astype(int)
 b=a[a['mode']==0].set_index(KEY);xs=np.load(D/f'context_{m:02}.npz');f=pd.DataFrame(xs['x'],index=xs['start']);f.columns=[f'x{i}' for i in range(f.shape[1])];rows=[]
 for arm in ARMS:
  u=a[a['mode']==arm].set_index(KEY);assert u.index.equals(b.index) or set(u.index)==set(b.index);u=u.reindex(b.index);d=u[METRICS]-b[METRICS];d['maturity']=u.common_maturity;d['changed']=(abs(d[METRICS])>1e-8).any(axis=1).astype(int);g=d.groupby(['start','horizon']);v=g[METRICS].mean();v['worst_cash']=g.net.min();v['worst_eq']=g.min_equity.min();v['worst_access']=g.access.min();v['changed']=g.changed.max();v['maturity']=g.maturity.max();v['n']=g.size();v=v[v.n==4].reset_index();v['arm']=arm;v['month']=m;v=v.join(f,on='start');rows.append(v)
 return pd.concat(rows,ignore_index=True),a
HEADS=METRICS+['worst_cash','worst_eq','worst_access']
def predict(m,kind):
 past=[];cut=int(R.qload(m)['t'][0]);cur,_=labels(m)
 for k in range(4,m):
  d,_=labels(k);past.append(d[d.maturity<cut])
 train=pd.concat(past,ignore_index=True)
 if kind=='short':train=train[train.horizon==120000].copy();cur=cur[cur.horizon==120000].copy()
 # Equal weight per distinct start even when multiple horizons occur. Each arm fit separately.
 features=[c for c in train if c.startswith('x')]+['horizon'];base=dict(verbosity=-1,num_threads=3,num_leaves=8,min_data_in_leaf=30,learning_rate=.06,lambda_l2=8,force_col_wise=True,deterministic=True,seed=42,max_bin=63)
 models={};metrics=[];outputs=[]
 for arm in ARMS:
  t=train[train.arm==arm].copy();v=cur[cur.arm==arm].copy();w=(1/t.groupby(['month','start']).start.transform('size')).to_numpy();X=t[features].to_numpy('f4');V=v[features].to_numpy('f4');active=t.changed.to_numpy(bool);store={};
  if kind=='wide' and active.any() and not active.all():
   model=lgb.train(dict(base,objective='binary'),lgb.Dataset(X,label=active.astype(int),weight=w),num_boost_round=24);model.save_model(str(D/f'{kind}_{m:02}_{arm}_active.txt'));store['active']=model
  for h in HEADS:
   y=t[h].to_numpy();ok=active if kind=='wide' else np.ones(len(y),bool);prob=store['active'].predict(V) if 'active' in store else np.ones(len(V))
   # Hurdle severity fit abstains to unconditional weighted mean if support is insufficient.
   if ok.sum()<30 or np.std(y[ok])<1e-12:
    c=float(np.average(y[ok],weights=w[ok])) if ok.any() else 0.;store[h]=c;pr=prob*c
   else:
    model=lgb.train(dict(base,objective='regression'),lgb.Dataset(X[ok],label=y[ok],weight=w[ok]),num_boost_round=32);model.save_model(str(D/f'{kind}_{m:02}_{arm}_{h}.txt'));store[h]=model;pr=prob*model.predict(V)
   v['p_'+h]=pr;metrics.append(dict(month=m,kind=kind,arm=arm,head=h,training=len(t),unique_starts=t[['month','start']].drop_duplicates().shape[0],changed_training=int(active.sum()),evaluation=len(v),mae=mean_absolute_error(v[h],pr),mean_pred=float(pr.mean()),mean_actual=float(v[h].mean())))
  models[arm]=store;outputs.append(v)
 meta={str(a):{h:v if isinstance(v,float) else f'{kind}_{m:02}_{a}_{h}.txt' for h,v in st.items()} for a,st in models.items()};(D/f'{kind}_{m:02}_models.json').write_text(json.dumps({'features':features,'models':meta},indent=2));save(D/f'fit_{kind}_{m:02}.csv',metrics);d=pd.concat(outputs);d.to_csv(D/f'pred_{kind}_{m:02}.csv',index=False)
 print('FIT',kind,m,'train',len(train),'changed',int(train.changed.sum()),'eval',len(d),flush=True)
def loadmodels(m,kind):
 a=json.loads((D/f'{kind}_{m:02}_models.json').read_text());return a['features'],{int(k):{h:lgb.Booster(model_file=str(D/v)) if isinstance(v,str) else v for h,v in v.items()} for k,v in a['models'].items()}
def infer(m,kind,x,h):
 fs,ms=loadmodels(m,kind);X=np.column_stack([x,np.full(len(x),h,dtype='f4')]);out={}
 for a,store in ms.items():
  p=store['active'].predict(X,num_threads=3) if 'active'in store else np.ones(len(X));out[a]=np.column_stack([p*(store[k].predict(X,num_threads=3) if not isinstance(store[k],float) else store[k]) for k in HEADS])
 return out
def select(pred,strict=False):
 # Fixed multiobjective guard; no use of realized validation label or assigned latency. Conservative in uncertain states.
 n=len(next(iter(pred.values())));best=np.zeros(n,'i4');gain=np.zeros(n)
 for arm,z in pred.items():
  v={h:z[:,i] for i,h in enumerate(HEADS)};eps=1e-9;ok=(v['net']>gain+eps)&(v['min_equity']>=-eps)&(v['access']>=-eps)&(v['negative']<=eps)&(v['late']<=eps)&(v['restored']>=-eps)
  if strict:ok&=(v['worst_access']>=-eps)&(v['worst_eq']>=-eps)&(v['worst_cash']>=-eps)
  best[ok]=arm;gain[ok]=v['net'][ok]
 return best

def test(m,kind):
 a=Replay(m);days=[(typ,lo,hi) for typ,lo,hi in a.cohorts if typ=='day'];starts=np.array([lo for _,lo,_ in days]);x=np.stack([a.features(int(lo)) for lo in starts]);p=infer(m,kind,x,120000);chosen=select(p)
 if kind=='wide':
  # Wider model adds a second horizon; authority only when the same arm passes both forecasts.
  other=select(infer(m,kind,x,300000));chosen=np.where(chosen==other,chosen,0)
 rows=[];path=D/f'route_{kind}_{m:02}.csv';old=pd.read_csv(path).to_dict('records') if path.exists() else [];done={(r['key'],r['latency']) for r in old};
 for (typ,lo,hi),arm in zip(days,chosen):
  for lat in LATS:
   key=a.dates[lo]
   if (key,lat) in done:continue
   o,r=a.simulate(lo,hi,int(arm),lat)
   base=pd.read_csv(P/f'control_{m:02}.csv' if arm==0 else P/f'adaptive_cash_guard_{m:02}.csv' if arm==5 else D/f'full_{m:02}_{arm}.csv').set_index(['period','key','latency']).loc[(typ,key,lat)];assert abs(base.net-r['net'])<1e-5 and base.closed==r['closed'] and abs(base.min_equity-r['min_equity'])<1e-5 and base.late==r['late']
   old.append(dict(month=m,period=typ,key=key,mode=int(arm),latency=lat,kind=kind,**r));save(path,old)
 print('ROUTE',kind,m,'selected',dict(zip(*np.unique(chosen,return_counts=True))),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='fit':predict(int(sys.argv[2]),sys.argv[3])
 else:test(int(sys.argv[2]),sys.argv[3])

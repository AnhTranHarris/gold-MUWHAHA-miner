"""Prior-month paired action effects and group-supported selective policy.
Predict only from current causal event. Offline branch labels never reach replay callback.
"""
from release import *
import json,lightgbm as lgb
from scipy.stats import t as tdist
H=['net','gross_loss','min_equity','access','restored','negative','late','utility']
# No identity, latency, price level, absolute date. Exclude previous fitted-head scores for transfer across cold-start states.
IDX=[0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,18,19,20,21,22,23,24,25,26,27,31,32,33,34,35,38,39,41,42]
FEAT=[f'x{i}' for i in IDX]
def util(x):return np.where(x>=0,np.log1p(np.maximum(x,0)),x)
def data(m):
 a=pd.read_csv(D/f'branches_{m:02}_60.csv');a['d_utility']=util(a.alt_terminal_reserve.to_numpy())-util(a.base_terminal_reserve.to_numpy());a['group']=a.month*1000000+a.first_id;a['day']=a.ms//86400000;return a

def fit(m):
 cut=int(R.qload(m)['t'][0]);tr=pd.concat([data(k) for k in range(3,m)],ignore_index=True);tr=tr[tr.maturity<cut].copy();report=[];meta={}
 for act in [1,2]:
  t=tr[tr.act==act];g=t.group.to_numpy('i8');days=t.day.to_numpy('i8');X=t[FEAT].to_numpy('f4');Y=t[['d_'+h for h in H]].to_numpy('f8');w=(1/t.groupby('group').group.transform('size')).to_numpy();w=w/w.mean() if len(w) else w
  if not len(t):continue
  store={};means=np.average(Y,weights=w,axis=0)
  for i,h in enumerate(H):
   if np.std(Y[:,i])<1e-12:store[h]={'constant':float(means[i])}
   else:
    model=lgb.train(dict(objective='regression',verbosity=-1,num_threads=2,num_leaves=9,max_depth=4,min_data_in_leaf=40,learning_rate=.05,lambda_l2=10,force_col_wise=True,deterministic=True,seed=41,max_bin=63),lgb.Dataset(X,label=Y[:,i],weight=w),num_boost_round=45);name=f'm{m:02}_a{act}_{h}.txt';model.save_model(str(D/name));store[h]={'file':name}
   report.append(dict(month=m,action=act,head=h,n=len(t),groups=len(np.unique(g)),days=len(np.unique(days)),mean=means[i]))
  p=f'm{m:02}_a{act}_support.npz';np.savez_compressed(D/p,X=X,Y=Y,g=g,days=days);meta[str(act)]={'heads':store,'support':p,'mean':means.tolist()}
 (D/f'model_{m:02}.json').write_text(json.dumps(meta,indent=2));pd.DataFrame(report).to_csv(D/f'fit_{m:02}.csv',index=False)
class Model:
 def __init__(self,m):
  self.m=m;self.models={};meta=json.loads((D/f'model_{m:02}.json').read_text())
  for act,v in meta.items():
   a=int(act);r=dict(np.load(D/v['support']));x=r['X'];ctr=np.median(x,axis=0);scale=np.maximum(np.quantile(x,.75,axis=0)-np.quantile(x,.25,axis=0),np.maximum(np.std(x,axis=0)*.2,.05));z=(x-ctr)/scale
   heads=[lgb.Booster(model_file=str(D/v['heads'][h]['file'])) if 'file' in v['heads'][h] else float(v['heads'][h]['constant']) for h in H];self.models[a]=(heads,r,ctr,scale,z,np.array(v['mean']))
 def predict(self,act,x):
  heads=self.models[act][0];return np.column_stack([np.full(len(x),b) if isinstance(b,float) else b.predict(x,num_threads=1) for b in heads])
 def local(self,act,x):
  _,r,c,s,z,_=self.models[act];dist=np.mean(np.minimum(((x-c)/s-z)**2,100),axis=1);order=np.argsort(dist,kind='stable');_,first=np.unique(r['g'][order],return_index=True);ix=order[np.sort(first)[:32]];Y=r['Y'][ix];days=r['days'][ix];a=Y.mean(axis=0);u=np.array([Y[days==d,-1].mean() for d in np.unique(days)]);nd=len(u);lb=u.mean()-tdist.ppf(.9,nd-1)*u.std(ddof=1)/np.sqrt(nd) if nd>=4 else -np.inf;return a,len(ix),nd,lb
 def choose(self,act,x,kind):
  if act not in self.models:return 0
  if len(np.unique(self.models[act][1]['g']))<16:return 0
  p=self.predict(act,x.reshape(1,-1))[0]
  # Learned risk-sensitive action value; cash and protection are both required, not generic monetary stops.
  if not (p[-1]>0 and p[0]>0 and p[3]>=-1e-9 and p[5]<=1e-9 and p[6]<=1e-9):return 0
  if kind=='supported':
   a,n,nd,lb=self.local(act,x)
   if not(n>=16 and nd>=4 and lb>0 and a[0]>0 and a[2]>=-1e-9 and a[3]>=-1e-9 and a[5]<=1e-9 and a[6]<=1e-9):return 0
  return act

def forecast(m):
 a=data(m);mod=Model(m);pred=np.full((len(a),len(H)),np.nan);rows=[]
 for act in [1,2]:
  idx=np.flatnonzero(a.act.to_numpy()==act)
  if act not in mod.models:continue
  X=a.iloc[idx][FEAT].to_numpy('f4');y=a.iloc[idx][['d_'+h for h in H]].to_numpy();p=mod.predict(act,X);pred[idx]=p;mean=mod.models[act][-1]
  for i,h in enumerate(H):rows.append(dict(month=m,act=act,head=h,n=len(idx),mae=np.mean(abs(y[:,i]-p[:,i])),mean_mae=np.mean(abs(y[:,i]-mean[i]))))
  for i,h in enumerate(H):a.loc[a.index[idx],'pred_'+h]=p[:,i]
 for k in ['direct','supported']:
  c=np.zeros(len(a),'i1');valid=np.flatnonzero(np.isfinite(pred[:,0])&(pred[:,-1]>0)&(pred[:,0]>0)&(pred[:,3]>=-1e-9)&(pred[:,5]<=1e-9)&(pred[:,6]<=1e-9))
  for i in valid:
   if k=='direct':c[i]=int(a.act.iloc[i]);continue
   x=a.iloc[i][FEAT].to_numpy('f4');act=int(a.act.iloc[i]);v,n,nd,lb=mod.local(act,x)
   if n>=16 and nd>=4 and lb>0 and v[0]>0 and v[2]>=-1e-9 and v[3]>=-1e-9 and v[5]<=1e-9 and v[6]<=1e-9:c[i]=act
  a[k]=c
 pd.DataFrame(rows).to_csv(D/f'forecast_{m:02}.csv',index=False);a[['month','start','latency','first_id','ord','ms','act','maturity']+['d_'+h for h in H]+['pred_'+h for h in H]+['direct','supported']].to_csv(D/f'pred_{m:02}.csv',index=False);print('FORECAST',m,[(k,int((a[k]>0).sum()),float(a.loc[a[k]>0,'d_net'].sum())) for k in ['direct','supported']],flush=True)

def daily(m,kind,max_changes=1):
 a=Replay(m);mod=Model(m);path=D/f'daily_{m:02}_{kind}_{max_changes}.csv';rows=pd.read_csv(path).to_dict('records') if path.exists() else [];done={(r['key'],int(r['latency'])) for r in rows};p= D.parent/'plerci_episode'/f'full_{m:02}_6.csv';prior=pd.read_csv(p).query("period=='day'").set_index(['key','latency']);
 for typ,lo,hi in a.cohorts:
  if typ!='day':continue
  key=a.dates[lo]
  for lat in LATS:
   if (key,lat) in done:continue
   b,br,bv=a.run(lo,hi,lat,collect=1);orig,old=a.simulate(lo,hi,6,lat);assert np.array_equal(b,orig);z=prior.loc[(key,lat)];assert abs(br['net']-z.net)<1e-6 and br['late']==z.late and abs(br['min_equity']-z.min_equity)<1e-6
   errors=[];calls=[0];accepted=[]
   def cb(ptr,n,stage):
    try:
     x=np.ctypeslib.as_array(ptr,shape=(n,)).copy();act=2 if x[41] else 1;calls[0]+=1;res=mod.choose(act,x[IDX].astype('f4'),kind)
     if res:accepted.append((act,stage))
     return res
    except Exception as exc:errors.append(repr(exc));return 0
   o,r,v=a.run(lo,hi,lat,callback=cb,max_changes=max_changes) if len(bv) else (b,br,bv);assert not errors,errors
   rows.append(dict(month=m,key=key,latency=lat,kind=kind,max_changes=max_changes,base_net=br['net'],base_equity=br['min_equity'],base_late=br['late'],base_loss=br['gross_loss'],base_closed=br['closed'],candidate_events=len(bv),model_calls=calls[0],release_count=sum(x[0]==1 for x in accepted),veto_count=sum(x[0]==2 for x in accepted),changed_receipts=int((o!=b).any(1).sum()),control_parity=len(b),**r));save_daily(path,rows)
  print('DAY',m,kind,key,flush=True)

def save_daily(path,rows):
 t=path.with_suffix('.tmp');pd.DataFrame(rows).to_csv(t,index=False);os.replace(t,path)
if __name__=='__main__':
 cmd=sys.argv[1];m=int(sys.argv[2]);
 if cmd=='fit':fit(m);forecast(m)
 else:daily(m,sys.argv[3],int(sys.argv[4]))

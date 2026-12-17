"""Competing financial consequences: parent-cliff rescue/harm and subsequent closure chain.
All training labels mature before the forward month/day. No realized stress input.
"""
from model import *
K=['net','utility','min_equity','late','access','negative','parent_reserve','chain_cliff','no_later_admission','rescue','harm','alt_cliff','base_cliff']
def dataset(m):
 a=pd.read_csv(D/f'wide_branches_{m:02}.csv');a['d_utility']=util(a.alt_terminal_reserve.to_numpy())-util(a.base_terminal_reserve.to_numpy());a['d_rescue']=((a.base_parent_cliff==1)&(a.alt_parent_cliff==0)).astype(float);a['d_harm']=((a.base_parent_cliff==0)&(a.alt_parent_cliff==1)).astype(float);a['d_alt_cliff']=a.alt_parent_cliff;a['d_base_cliff']=a.base_parent_cliff;a['group']=a.month*1000000+a.first_id;a['day']=a.ms//86400000;return a

def fit_cap(m):
 cut=int(R.qload(m)['t'][0]);tr=pd.concat([dataset(k) for k in range(3,m)],ignore_index=True);tr=tr[tr.maturity<cut].copy();report=[];meta={}
 for act in [1,2]:
  t=tr[tr.act==act];g=t.group.to_numpy('i8');days=t.day.to_numpy('i8');X=t[FEAT].to_numpy('f4');Y=t[['d_'+h for h in K]].to_numpy('f8');w=(1/t.groupby('group').group.transform('size')).to_numpy();w=w/w.mean() if len(w) else w
  if not len(t):continue
  store={};means=np.average(Y,weights=w,axis=0)
  for i,h in enumerate(K):
   if np.std(Y[:,i])<1e-12:store[h]={'constant':float(means[i])}
   else:
    binary=h in ['rescue','harm','alt_cliff','base_cliff'];model=lgb.train(dict(objective='binary' if binary else 'regression',verbosity=-1,num_threads=2,num_leaves=9,max_depth=4,min_data_in_leaf=40,learning_rate=.05,lambda_l2=10,force_col_wise=True,deterministic=True,seed=41,max_bin=63),lgb.Dataset(X,label=Y[:,i],weight=w),num_boost_round=48);name=f'cap{m:02}_a{act}_{h}.txt';model.save_model(str(D/name));store[h]={'file':name}
   report.append(dict(month=m,action=act,head=h,n=len(t),groups=len(np.unique(g)),days=len(np.unique(days)),mean=means[i]))
  p=f'cap{m:02}_a{act}_support.npz';np.savez_compressed(D/p,X=X,Y=Y,g=g,days=days);meta[str(act)]={'heads':store,'support':p,'mean':means.tolist()}
 (D/f'capital_{m:02}.json').write_text(json.dumps(meta,indent=2));pd.DataFrame(report).to_csv(D/f'capfit_{m:02}.csv',index=False)

class Capital:
 def __init__(self,m,day=None):
  self.models={};self.m=m;self.day=day;meta=json.loads((D/f'capital_{m:02}.json').read_text());self.direct=Model(m);self.adaptive=None
  if day is not None:
   a=dataset(m);self.adaptive=a[a.maturity<day*86400000].copy()
  for act,v in meta.items():
   a=int(act);r=dict(np.load(D/v['support']));x=r['X'];ctr=np.median(x,axis=0);scale=np.maximum(np.quantile(x,.75,axis=0)-np.quantile(x,.25,axis=0),np.maximum(np.std(x,axis=0)*.2,.05));z=(x-ctr)/scale
   heads=[lgb.Booster(model_file=str(D/v['heads'][h]['file'])) if 'file' in v['heads'][h] else float(v['heads'][h]['constant']) for h in K];self.models[a]=(heads,r,ctr,scale,z,np.array(v['mean']))
 def predict(self,act,x):
  heads=self.models[act][0];return np.column_stack([np.full(len(x),b) if isinstance(b,float) else b.predict(x,num_threads=1) for b in heads])
 def configure_day(self,day,all_data):
  self.day=day;self.adaptive=all_data[all_data.maturity<day*86400000].copy();self.mem={}
  for act in [1,2]:
   if act not in self.models:continue
   _,r,c,s,z,_=self.models[act];d=self.adaptive[self.adaptive.act==act];self.mem[act]=(np.concatenate([z,(d[FEAT].to_numpy('f4')-c)/s]),np.concatenate([r['Y'],d[['d_'+h for h in K]].to_numpy()]),np.r_[r['g'],d.group.to_numpy('i8')],np.r_[r['days'],d.day.to_numpy('i8')]);
 def local(self,act,x):
  _,r,c,s,z,_=self.models[act];y,g,days=r['Y'],r['g'],r['days'];
  if self.day is not None and act in self.mem:z,y,g,days=self.mem[act]
  dist=np.mean(np.minimum(((x-c)/s-z)**2,100),axis=1);order=np.argsort(dist,kind='stable');_,first=np.unique(g[order],return_index=True);ix=order[np.sort(first)[:32]];Y=y[ix];nd=len(np.unique(days[ix]));return Y.mean(axis=0),len(ix),nd,int((Y[:,9]>0).sum()),int((Y[:,10]>0).sum())
 def choose(self,act,x,kind):
  if act not in self.models:return 0
  p=self.predict(act,x.reshape(1,-1))[0];# joint rescue/harm probability; also require expected reserve utility and no predicted deadline deterioration
  q=(p[9]>p[10] and p[6]>0 and p[1]>0 and p[2]>=-1e-9 and p[3]<=1e-9 and p[7]<=1e-9 and p[8]<=1e-9)
  if kind=='cliff':return act if q else 0
  if kind=='cooperative':return act if q else self.direct.choose(act,x,'supported')
  if kind=='adaptive':
   # Prior-day fully matured alternative research labels only. Require local improvement on cash or capital utility, no harm/deadline increase.
   if not q:return self.direct.choose(act,x,'supported')
   v,n,nd,rescues,harms=self.local(act,x)
   if n>=16 and nd>=4 and rescues>harms and v[1]>0 and v[2]>=-1e-9 and v[3]<=1e-9 and v[7]<=1e-9 and v[8]<=1e-9:return act
  return 0

def forecast_cap(m):
 a=dataset(m);mod=Capital(m);pred=np.full((len(a),len(K)),np.nan);out=[]
 for act in [1,2]:
  ix=np.flatnonzero(a.act.to_numpy()==act)
  if act not in mod.models:continue
  X=a.iloc[ix][FEAT].to_numpy('f4');y=a.iloc[ix][['d_'+h for h in K]].to_numpy();p=mod.predict(act,X);pred[ix]=p;mean=mod.models[act][-1]
  for i,h in enumerate(K):
   binary=h in ['rescue','harm','alt_cliff','base_cliff'];err=(lambda x:np.mean(x*x)) if binary else (lambda x:np.mean(abs(x)));out.append(dict(month=m,act=act,head=h,n=len(ix),metric='Brier' if binary else 'MAE',error=err(y[:,i]-p[:,i]),control_error=err(y[:,i]-mean[i])))
 for i,h in enumerate(K):a['pred_'+h]=pred[:,i]
 eligible=np.isfinite(pred[:,0])&(pred[:,9]>pred[:,10])&(pred[:,6]>0)&(pred[:,1]>0)&(pred[:,2]>=-1e-9)&(pred[:,3]<=1e-9)&(pred[:,7]<=1e-9)&(pred[:,8]<=1e-9);a['cliff']=eligible.astype(int)*a.act;print('CLIFF FORECAST',m,int(eligible.sum()),float(a.loc[eligible,'d_net'].sum()),'rescue/harm',a.loc[eligible,['d_rescue','d_harm']].sum().tolist(),flush=True)
 pd.DataFrame(out).to_csv(D/f'capforecast_{m:02}.csv',index=False);a[['month','start','latency','first_id','ord','ms','act','maturity']+['d_'+h for h in K]+['pred_'+h for h in K]+['cliff']].to_csv(D/f'cappred_{m:02}.csv',index=False)

def full_cap(m,kind,max_changes):
 a=Replay(m);mod=Capital(m);all_data=dataset(m) if kind=='adaptive' else None;path=D/f'capdaily_{m:02}_{kind}_{max_changes}.csv';rows=pd.read_csv(path).to_dict('records') if path.exists() else [];done={(r['key'],int(r['latency'])) for r in rows};prior=pd.read_csv(D.parent/'plerci_episode'/f'full_{m:02}_6.csv').query("period=='day'").set_index(['key','latency']);
 for typ,lo,hi in a.cohorts:
  if typ!='day':continue
  key=a.dates[lo]
  if kind=='adaptive':mod.configure_day(int(a.times[a.f[lo]]//86400000),all_data)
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
   rows.append(dict(month=m,key=key,latency=lat,kind=kind,max_changes=max_changes,base_net=br['net'],base_equity=br['min_equity'],base_late=br['late'],base_loss=br['gross_loss'],base_closed=br['closed'],candidate_events=len(bv),model_calls=calls[0],release_count=sum(x[0]==1 for x in accepted),veto_count=sum(x[0]==2 for x in accepted),changed_receipts=int((o!=b).any(1).sum()),control_parity=len(b),matured_prior_day_contexts=len(mod.adaptive) if kind=='adaptive' else 0,**r));save_daily(path,rows)
  print('DAY',m,kind,key,flush=True)
if __name__=='__main__':
 cmd=sys.argv[1];m=int(sys.argv[2]);
 if cmd=='fit':fit_cap(m);forecast_cap(m)
 else:full_cap(m,sys.argv[3],int(sys.argv[4]))

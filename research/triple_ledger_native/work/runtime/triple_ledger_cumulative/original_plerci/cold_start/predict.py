from features import *
import lightgbm as lgb,json
from capital_model import Capital, util
# All outcome labels are paired offline branch results. Delay and trade identifiers are not features.
CORE=['rescue','harm','parent','utility','eq','late','chain','access','net','deficit']
TH=[0,.25,.5,1,2,5]
DIST=[f'{a}{i}' for a in ['hold','act'] for i in range(len(TH))]
HEADS=CORE+DIST
BIN={'rescue','harm',*DIST}
PARAM=dict(verbosity=-1,num_threads=2,num_leaves=9,max_depth=4,min_data_in_leaf=40,learning_rate=.05,lambda_l2=10,force_col_wise=True,deterministic=True,seed=41,max_bin=63)
def data(m):
 a=enrich(m);a['rescue']=((a.base_parent_cliff==1)&(a.alt_parent_cliff==0)).astype(float);a['harm']=((a.base_parent_cliff==0)&(a.alt_parent_cliff==1)).astype(float)
 for k,v in [('parent','d_parent_reserve'),('eq','d_min_equity'),('late','d_late'),('chain','d_chain_cliff'),('access','d_no_later_admission'),('net','d_net')]:a[k]=a[v]
 a['utility']=util(a.alt_terminal_reserve.to_numpy())-util(a.base_terminal_reserve.to_numpy());a['deficit']=np.maximum(0,-a.alt_chain_min_reserve)-np.maximum(0,-a.base_chain_min_reserve)
 for i,t in enumerate(TH):
  a[f'hold{i}']=(a.base_chain_min_reserve < -t).astype(float);a[f'act{i}']=(a.alt_chain_min_reserve < -t).astype(float)
 a['group']=a.month*1000000+a.first_id;a['day']=a.ms//86400000
 return a

def fit_head(X,y,w,path,binary):
 if np.ptp(y)<1e-12:return {'constant':float(y[0])}
 b=lgb.train(dict(PARAM,objective='binary' if binary else 'regression'),lgb.Dataset(X,label=y,weight=w),num_boost_round=48);b.save_model(str(path));return {'file':path.name}
def predict_heads(heads,X):return np.column_stack([np.full(len(X),b) if isinstance(b,float) else b.predict(X,num_threads=1) for b in heads])
def load_heads(meta,names):return [float(meta[h]['constant']) if 'constant' in meta[h] else lgb.Booster(model_file=str(D/meta[h]['file'])) for h in names]
def fit(m):
 cut=int(R.qload(m)['t'][0]);tr=pd.concat([data(k) for k in range(2,m)],ignore_index=True);tr=tr[tr.maturity<cut];meta={};summary=[]
 for act in [1,2]:
  a=tr[tr.act==act];g=a.group.to_numpy('i8');w=1/a.groupby('group').group.transform('size').to_numpy();w=w/w.mean() if len(w) else w
  if len(a)==0:continue
  y=a[HEADS].to_numpy('f8');mean=np.average(y,weights=w,axis=0);meta[str(act)]={}
  for variant,feat,names in [('base',BASE,CORE),('regime',ALL,HEADS)]:
   X=a[feat].to_numpy('f4');store={}
   for h in names:store[h]=fit_head(X,a[h].to_numpy('f8'),w,D/f'm{m:02}_{act}_{variant}_{h}.txt',h in BIN)
   meta[str(act)][variant]=dict(heads=store,mean=mean[:len(names)].tolist());summary.append(dict(month=m,action=act,variant=variant,rows=len(a),distinct_parents=len(np.unique(g)),days=a.day.nunique(),maturity_max=int(a.maturity.max()),cutoff=cut,heads=len(names)))
 # Source prognostic heads only; no source exit/action labels passed to HybridGate training.
 src=pd.concat([source(k) for k in range(2,m)],ignore_index=True);src=src[src.maturity<cut];X=src[SOURCE].to_numpy('f4');w=1/src.groupby('id').id.transform('size').to_numpy();w/=w.mean();meta['source']={}
 for h,y in [('recovery',(src.continuation_gain>.25).astype(float)),('loss',(src.net<0).astype(float))]:meta['source'][h]=fit_head(X,y.to_numpy(),w,D/f'source{m:02}_{h}.txt',True)
 summary.append(dict(month=m,action=0,variant='source',rows=len(src),distinct_parents=src.id.nunique(),days=np.nan,maturity_max=int(src.maturity.max()),cutoff=cut,heads=2))
 (D/f'model{m:02}.json').write_text(json.dumps(meta,indent=2));pd.DataFrame(summary).to_csv(D/f'fit{m:02}.csv',index=False);print('FIT',m,len(tr),len(src),flush=True)
class Predictor:
 def __init__(self,m):
  self.m=m;meta=json.loads((D/f'model{m:02}.json').read_text());self.models={};self.means={}
  for act in [1,2]:
   if str(act) not in meta:continue
   for variant,heads in [('base',CORE),('regime',HEADS)]:
    v=meta[str(act)][variant];self.models[(act,variant)]=load_heads(v['heads'],heads);self.means[(act,variant)]=np.array(v['mean'])
  self.source=load_heads(meta['source'],['recovery','loss']);self.parent=Capital(4 if m==4 else 5) if m>=4 else None
  self.tr=pd.concat([data(k) for k in range(2,m)],ignore_index=True);self.tr=self.tr[self.tr.maturity<int(R.qload(m)['t'][0])].copy();self.today=None;self.mem={}
  self.bidx=[int(s[1:]) for s in BASE];self.aidx=[int(s[1:]) for s in ALL];self.sidx=[int(s[1:]) for s in SOURCE]
 def predict(self,act,X,variant):
  p=predict_heads(self.models[(act,variant)],X)
  if variant=='regime':
   # Enforce monotone CDF of capital depletion magnitudes for each alternative.
   for i in [len(CORE),len(CORE)+len(TH)]:p[:,i:i+len(TH)]=np.minimum.accumulate(np.clip(p[:,i:i+len(TH)],0,1),axis=1)
  return p
 def configure_day(self,day,month_data):
  # Strictly prior-day shadow outcomes; not live shadow execution or own-policy learning.
  cutoff=day*86400000;d=month_data[month_data.maturity<cutoff];self.today=day;self.mem={}
  for act in [1,2]:
   a=pd.concat([self.tr[self.tr.act==act],d[d.act==act]],ignore_index=True)
   if len(a)==0:continue
   X=a[ALL].to_numpy('f4');ctr=np.median(X,axis=0);scale=np.maximum(np.quantile(X,.75,axis=0)-np.quantile(X,.25,axis=0),np.maximum(np.std(X,axis=0)*.2,.05));self.mem[act]=(ctr,scale,(X-ctr)/scale,a[HEADS].to_numpy(),a.group.to_numpy('i8'),a.day.to_numpy('i8'))
 def local(self,act,x):
  if act not in self.mem:return None
  ctr,scale,z,y,g,days=self.mem[act];d=np.mean(np.minimum(((x-ctr)/scale-z)**2,100),axis=1);order=np.argsort(d,kind='stable');_,fi=np.unique(g[order],return_index=True);ix=order[np.sort(fi)[:32]];return y[ix].mean(0),len(ix),len(np.unique(days[ix]))
 @staticmethod
 def gate(p):return p[0]>p[1] and p[2]>0 and p[3]>0 and p[4]>=-1e-9 and p[5]<=1e-9 and p[6]<=1e-9 and p[7]<=1e-9
 def choose(self,act,x,kind,parent=True):
  if parent and self.parent is not None:
   c=self.parent.choose(act,x[self.bidx].astype('f4'),'cooperative')
   if c:return c
  if kind=='control':return 0
  v='base' if kind=='base' else 'regime'
  if (act,v) not in self.models:return 0
  X=x[self.bidx if v=='base' else self.aidx].astype('f4');p=self.predict(act,X[None],v)[0]
  if not self.gate(p):return 0
  if kind in ['distribution','source','adaptive']:
   if p[9]>1e-9 or np.any(p[len(CORE)+len(TH):]-p[len(CORE):len(CORE)+len(TH)]>1e-9):return 0
  if kind in ['source','adaptive'] and act==1:
   sp=predict_heads(self.source,x[self.sidx].astype('f4')[None])[0]
   # Guard high-recovery source teaching states when branch forecast also predicts a net cost.
   if sp[0]>.5 and p[8]<0:return 0
  if kind=='adaptive':
   a=self.local(act,X)
   if a is None:return 0
   y,n,nd=a
   if n<16 or nd<4 or not self.gate(y) or y[9]>0:return 0
  return act

def forecast(m):
 a=data(m);mod=Predictor(m);rows=[];pred=[]
 for act in [1,2]:
  t=a[a.act==act]
  if not len(t):continue
  for variant,feat,names in [('base',BASE,CORE),('regime',ALL,HEADS)]:
   if (act,variant) not in mod.models:continue
   p=mod.predict(act,t[feat].to_numpy('f4'),variant);Y=t[names].to_numpy();mean=mod.means[(act,variant)]
   for i,h in enumerate(names):
    fun=(lambda x:np.mean(x*x)) if h in BIN else (lambda x:np.mean(abs(x)));rows.append(dict(month=m,act=act,variant=variant,head=h,n=len(t),error=fun(p[:,i]-Y[:,i]),empirical_error=fun(mean[i]-Y[:,i])))
   z=t[['month','start','latency','first_id','ord','ms','maturity','act','d_net','d_gross_loss','d_min_equity','rescue','harm']].copy();z['variant']=variant
   for i,h in enumerate(names):z['p_'+h]=p[:,i]
   pred.append(z)
 pd.DataFrame(rows).to_csv(D/f'forecast{m:02}.csv',index=False);pd.concat(pred).to_csv(D/f'pred{m:02}.csv',index=False)
 # Transfer validation of source prognostic predictions against actual branch continuation, not a source oracle.
 p=predict_heads(mod.source,a[SOURCE].to_numpy('f4'));lab=(a.base_parent_cash-a.x2>.25).to_numpy();lab2=(a.base_parent_cash<0).to_numpy();pd.DataFrame([dict(month=m,n=len(a),head='recovery',actual=lab.mean(),pred=p[:,0].mean(),brier=np.mean((p[:,0]-lab)**2)),dict(month=m,n=len(a),head='loss',actual=lab2.mean(),pred=p[:,1].mean(),brier=np.mean((p[:,1]-lab2)**2))]).to_csv(D/f'source_transfer{m:02}.csv',index=False)
 print('FORECAST',m,len(a),flush=True)
if __name__=='__main__':
 for m in map(int,sys.argv[1:]):fit(m);forecast(m)

import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='4'
import numpy as np,pandas as pd,joblib,json,hashlib
from pathlib import Path
from lightgbm import LGBMClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from numba import njit
O=Path(__file__).parent;W=Path('/tmp/aovl2/work');C=Path('/tmp/aovl4');T=Path('/tmp/aovl5');V=Path('/mnt/data/AOVL30_v4');P=Path('/mnt/data/AOVL30_v2');D=np.dtype([('id','<i8'),('t','<i8'),('decision_t','<i8'),('f','<i4'),('kind','<i4'),('complete','<i4'),('gap','<i4'),('y','<f4',(2,12)),('x','<f4',(228,))]);cut=int(np.datetime64('2026-05-21','ms').astype('int64'))
# Explicitly include old causal structural summaries, not historical predictions in the first-stage models.
cols=np.array([j for k in range(12) for j in [16*k,16*k+1,16*k+6,16*k+8,16*k+9,16*k+10,16*k+11,16*k+14]]+list(range(192,228)))
base=joblib.load(V/'competing_heads.joblib');heads=joblib.load(V/'fusion_models.joblib');names=['R1','R2','R3','R4','R5A','R5B','R5B_imitation','R5B_native','R5C','R5D','R5E_coop','native_economic','reference_path']
def load(m):
 r=np.memmap(W/f'rows{m:02}.bin',D,'r');z=np.load(C/f'{m}.npz');i=np.flatnonzero(r['kind']>0);i=i[np.r_[True,np.diff(r['f'][i])!=0]];seq=np.memmap(T/f'seq{m:02}.bin','f4','r',shape=(len(r),210));return r,z,seq,i
def feats(r,seq,i):return np.nan_to_num(np.column_stack([r['x'][i][:,cols],seq[i]]),nan=0,posinf=0,neginf=0).astype('f4')
rng=np.random.default_rng(271126);buf={k:[] for k in ['native30','reference30','native_late','buy50','sell50']};labels={k:[] for k in buf}
if not (O/'sequence_heads.joblib').exists():
 for m in range(1,5):
  r,z,seq,i=load(m);y=z['y'];v=z['v'];good=v[:,1]&(r['t']-r['decision_t']<=2000);ref=np.flatnonzero(r['kind']==0)
  for k in list(buf):
   j=2 if k=='native_late' else 1; pool=ref if k=='reference30' else i
   if k in ['buy50','sell50']:ix=pool[good[pool]];target=y[:,int(k=='sell50'),2]>=50
   else:ix=pool[good[pool]&((y[pool,:,j]>0).sum(1)==1)];target=y[:,1,j]>0
   ix=np.sort(rng.choice(ix,min(len(ix),22000),replace=False));buf[k].append(feats(r,seq,ix));labels[k].append(target[ix])
  print('sample',m,flush=True)
 models={};receipt={}
 for k in list(buf):
  x=np.concatenate(buf[k]);y=np.concatenate(labels[k]);model=LGBMClassifier(n_estimators=48,num_leaves=23,max_depth=6,learning_rate=.07,min_child_samples=180,reg_lambda=5,verbosity=-1,n_jobs=4,max_bin=63,random_state=427);model.fit(x,y);models[k]=model;receipt[k]=len(y);del buf[k],labels[k],x,y;print('fit',k,receipt[k],flush=True)
 joblib.dump(models,O/'sequence_heads.joblib');(O/'fit_receipt.json').write_text(json.dumps(receipt,indent=2))
else:models=joblib.load(O/'sequence_heads.joblib')
def precompute(m):
 r,z,seq,i=load(m);x=z['x'][i];new=feats(r,seq,i);ps=np.column_stack([models[k].predict_proba(new)[:,1] for k in models]);pbase=.2*base['15'].predict_proba(x)[:,1]+.3*base['30'].predict_proba(x)[:,1]+.5*base['late'].predict_proba(x)[:,1];p={k:np.column_stack([heads[s,k].predict_proba(x)[:,1] for s in range(2)]) for k in ['p15','late','late50','late100']};opp=.15*p['p15']+.25*p['late']+.35*p['late50']+.25*p['late100'];diff=np.column_stack([z[k][i,1]-z[k][i,0] for k in names]);d=r['x'][i];vol=np.log1p(np.sqrt(np.expm1(np.minimum(d[:,66],25))+np.expm1(np.minimum(d[:,67],25))+np.expm1(np.minimum(d[:,68],25))+np.expm1(np.minimum(d[:,69],25))));trend=(d[:,144]+d[:,145])/(1+np.exp(d[:,158]/2));hour=(r['decision_t'][i]//3600000)%24;context=np.column_stack([vol,np.clip(trend,-4,4),np.sin(hour*np.pi/12),np.cos(hour*np.pi/12),d[:,225],d[:,72],d[:,73],d[:,226]]);return dict(i=i,ps=ps,base=pbase,opp=opp,diff=diff,context=context,hour=hour,y=z['y'][i],v=z['v'][i],t=r['t'][i],dt=r['decision_t'][i],f=r['f'][i])
for m in range(1,10):
 if not (T/f'pred{m}.npz').exists():np.savez(T/f'pred{m}.npz',**precompute(m));print('predict',m,flush=True)
def get(m):return dict(np.load(T/f'pred{m}.npz'))
def basis(a):
 p=a['ps'];return np.column_stack([a['base'],a['diff'],p[:,:3],p[:,4]-p[:,3],a['opp'][:,1]-a['opp'][:,0]])
a=get(5);y=a['y'];valid=a['v'][:,1]&(a['t']-a['dt']<=2000);tr=(a['dt']<cut-32000)&valid;cal=a['dt']>=cut;ex=(y[:,:,1]>0).sum(1)==1;z=basis(a);truth=y[:,1,1]>0
# Context-specific authority learned on early May only, using standalone scores (no Jan-Apr stacked fit).
scaler=StandardScaler().fit(z[tr&ex]);ctxscale=StandardScaler().fit(a['context'][tr]);
def features(a,inter):
 z=np.clip(scaler.transform(basis(a)),-6,6);c=np.clip(ctxscale.transform(a['context']),-5,5);return np.column_stack([z,c,(z[:,:,None]*c[:,None,:4]).reshape(len(z),-1)]) if inter else z
fit={}
for name,inter in [('Static_fusion',False),('Context_authority',True)]:
 model=LogisticRegression(C=.015,max_iter=150);model.fit(features(a,inter)[tr&ex],truth[tr&ex]);fit[name]=model
# Independently calibrated expert probabilities for causal online aggregation. Preserve all prior heads.
experts=[]
for k in range(z.shape[1]):
 e=LogisticRegression(C=.1,max_iter=100).fit(z[tr&ex,k:k+1],truth[tr&ex]);experts.append(e)
volcuts=np.quantile(a['context'][tr,0],[.33,.67]);trendcut=np.median(np.abs(a['context'][tr,1]));joblib.dump(dict(fit=fit,scaler=scaler,ctxscale=ctxscale,experts=experts,volcuts=volcuts,trendcut=trendcut),O/'authority.joblib')
@njit
def online(p,t,dt,valid,ex,truth,group):
 n,k=p.shape;gmax=54;loss=np.zeros((gmax,k));cnt=np.zeros(gmax);glob=np.zeros(k);gc=0.;out=np.empty(n);j=0
 for i in range(n):
  while j<i and t[j]+32000<=dt[i]:
   if valid[j] and ex[j]:
    g=group[j];cnt[g]=.99*cnt[g]+1;gc=.999*gc+1
    for h in range(k):
     ll=-np.log(max(1e-5,p[j,h] if truth[j] else 1-p[j,h]));loss[g,h]=.99*loss[g,h]+ll;glob[h]=.999*glob[h]+ll
   j+=1
  g=group[i];w=0.;v=0.
  for h in range(k):
   # shrink sparse context into global memory, soft likelihood weights; initial equal weights
   err=(loss[g,h]+20*glob[h]/max(gc,1))/(cnt[g]+20);q=np.exp(-20*err);w+=q;v+=q*p[i,h]
  out[i]=v/max(w,1e-30)
 return out
@njit
def schedule(t,dt,ok):
 slots=np.full(3,-1,np.int64);a=np.zeros(len(t),np.bool_);expired=0;blocked=0
 for i in range(len(t)):
  if not ok[i]:continue
  j=-1
  for k in range(3):
   if slots[k]<dt[i]:j=k;break
  if j<0:blocked+=1;continue
  if t[i]-dt[i]>2000:slots[j]=dt[i]+2000;expired+=1;continue
  a[i]=True;slots[j]=t[i]+30000
 return a,expired,blocked
def score(a):
 z=basis(a);p=a['ps'];base=a['base'];opp=a['opp'];ss={};ss['v4']=base;ss['Sequence_native']=p[:,0];ss['Sequence_ledger']=p[:,1];ss['Sequence_late']=p[:,2];ss['Sequence_mix']=.5*p[:,0]+.25*p[:,1]+.25*p[:,2]
 for name,inter in [('Static_fusion',False),('Context_authority',True)]:ss[name]=fit[name].predict_proba(features(a,inter))[:,1]
 pr=1/(1+np.exp(-np.clip(z*np.array([e.coef_[0,0] for e in experts])+np.array([e.intercept_[0] for e in experts]),-40,40)));vol=np.digitize(a['context'][:,0],volcuts);tr=np.where(a['context'][:,1]<-trendcut,0,np.where(a['context'][:,1]>trendcut,2,1));group=(a['hour']//4)*9+vol*3+tr;valid=a['v'][:,1]&(a['t']-a['dt']<=2000);y=a['y'];ex=(y[:,:,1]>0).sum(1)==1;ss['Adaptive_authority']=online(pr,a['t'],a['dt'],valid,ex,y[:,1,1]>0,group);ss['Cooperative_authority']=.5*ss['Context_authority']+.5*ss['Adaptive_authority'];r=np.arange(len(base));v4side=(base>.5).astype(int);v4opp=opp[r,v4side];result={}
 for k,pdir in ss.items():
  side=(pdir>.5).astype(int);result[k]=(side,v4opp) # exact matched opportunity schedule, no timing confound
 # separately expand opportunity evidence: independently trained late50 heads, rank fusion with existing opportunity model
 for k in ['Context_authority','Cooperative_authority','Sequence_mix']:
  s=(ss[k]>.5).astype(int);newopp=.6*opp[r,s]+.4*p[r,3+s];result[k+'_newopp']=(s,newopp)
 return result,group,pr,ss
# May calibration thresholds fixed to v4 threshold for matched entries; new scores use May held-out rank.
s,group,pr,ss=score(a);thresholds={};v4th=json.loads((V/'competing_selection.json').read_text())['thresholds']['Competing_opportunity'];
for k,(side,sc) in s.items():thresholds[k]={c:(float(np.quantile(sc[cal],1-float(c))) if k.endswith('newopp') else float(v4th[c])) for c in ['0.1','0.25','0.5']};thresholds[k]['1.0']=-1e30

def grade(a,s,ix,month,scope):
 rows=[];y=a['y'];v=a['v'];r=np.arange(len(y))
 for k,(side,sc) in s.items():
  for cov,th in thresholds[k].items():
   f,exp,blk=schedule(a['t'][ix],a['dt'][ix],sc[ix]>=th);i=ix[f];sel=y[i,side[i],:];g=v[i,1];g15=v[i,0];ex=((y[i,:,1]>0).sum(1)==1)&g;xl=((y[i,:,2]>0).sum(1)==1)&g;d=dict(scope=scope,month=month,model=k,coverage=cov,candidates=len(ix),selected=len(i),expired=exp,blocked=blk,strict30=int(g.sum()),p15=int(((sel[:,0]>0)&g15).sum()),p30=int(((sel[:,1]>0)&g).sum()),late=int(((sel[:,2]>0)&g).sum()),late50=int(((sel[:,2]>=50)&g).sum()),late100=int(((sel[:,2]>=100)&g).sum()),exclusive=int(ex.sum()),correct=int((ex&(sel[:,1]>0)).sum()),exclusive_late=int(xl.sum()),correct_late=int((xl&(sel[:,2]>0)).sum()),end15=int(((sel[:,3]>0)&g15).sum()),end30=int(((sel[:,4]>0)&g).sum()),regret=int((y[i,:,1].max(1)[g]-sel[g,1]).sum(dtype='int64')),peak=int(sel[g,1].sum(dtype='int64')))
   for si in range(2):mask=ex&(y[i,si,1]>0);d[f'exclusive_{si}']=int(mask.sum());d[f'correct_{si}']=int((mask&(side[i]==si)).sum())
   rows.append(d)
 return rows
calrows=grade(a,s,np.flatnonzero(cal),5,'May_heldout');q=pd.DataFrame(calrows);q['objective']=.5*q.late50/q.selected+.5*q.correct/q.exclusive;q.to_csv(O/'may_calibration.csv',index=False);chosen=q[q.coverage=='0.25'].sort_values('objective',ascending=False).iloc[0].model;(O/'selection.json').write_text(json.dumps(dict(selected=chosen,thresholds=thresholds,objective='equal weight exclusive30 correctness and late50 hit rate; May held-out only'),indent=2));print('selected',chosen,flush=True)
rows=[];contexts=[];qa=[]
for m in [6,7,8,9,1,2,3,4,5]:
 a=get(m);s,g,pr,ss=score(a);rows+=grade(a,s,np.arange(len(g)),m,'full');
 # compare independently scheduled matched times and paired exclusive-direction differences by source-clock band/vol/trend.
 y=a['y'];good=a['v'][:,1];ex=((y[:,:,1]>0).sum(1)==1)&good;ix=np.flatnonzero(schedule(a['t'],a['dt'],s['v4'][1]>=thresholds['v4']['0.25'])[0]);truth=y[:,1,1]>0;old=s['v4'][0]==truth
 for k,(side,sc) in s.items():
  if k.endswith('newopp'):continue
  new=side==truth
  for gr in np.unique(g[ix]):
   j=ix[(g[ix]==gr)&ex[ix]];contexts.append(dict(month=m,model=k,group=int(gr),n=len(j),correct=int(new[j].sum()),old_correct=int(old[j].sum()),new_only=int((new[j]&~old[j]).sum()),old_only=int((old[j]&~new[j]).sum())))
 # exact prefix parity under future label mutation and shortened sequence.
 n=min(4000,len(g));v=a['v'][:,1]&(a['t']-a['dt']<=2000);e=(y[:,:,1]>0).sum(1)==1;res=online(pr[:n],a['t'][:n],a['dt'][:n],v[:n],e[:n],truth[:n],g[:n]);assert np.array_equal(res,ss['Adaptive_authority'][:n]);qa.append(dict(month=m,prefix_rows=n,matched=n));print('graded',m,flush=True);pd.DataFrame(rows).to_csv(O/'monthly.csv',index=False);pd.DataFrame(contexts).to_csv(O/'context_paired.csv',index=False);pd.DataFrame(qa).to_csv(O/'online_prefix_qa.csv',index=False)
q=pd.DataFrame(rows);q.to_csv(O/'monthly.csv',index=False);pd.DataFrame(contexts).to_csv(O/'context_paired.csv',index=False);pd.DataFrame(qa).to_csv(O/'online_prefix_qa.csv',index=False)
for name,lo in [('all',1),('frozen',6)]:
 a=q[q.month>=lo].groupby(['model','coverage']).sum(numeric_only=True).drop(columns='month').reset_index()
 for k in ['p15','p30','late','late50','late100','end15','end30']:a[k+'_rate']=a[k]/a.selected
 a['exclusive_acc']=a.correct/a.exclusive;a['exclusive_late_acc']=a.correct_late/a.exclusive_late;a['buy_acc']=a.correct_0/a.exclusive_0;a['sell_acc']=a.correct_1/a.exclusive_1;a.to_csv(O/f'{name}.csv',index=False);print(name,a[a.coverage=='0.25'][['model','selected','p30_rate','late50_rate','exclusive_acc','buy_acc','sell_acc']].to_string(index=False),flush=True)

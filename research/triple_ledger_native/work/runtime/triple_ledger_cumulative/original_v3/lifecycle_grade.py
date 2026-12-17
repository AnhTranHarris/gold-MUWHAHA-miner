import sys,json
import numpy as np,pandas as pd
from numba import njit
from formula import P,O,W,get
@njit
def book(f,e,ok):
 slots=np.full(3,-1,np.int32);a=np.zeros(len(f),np.bool_)
 for i in range(len(f)):
  if ok[i]:
   for k in range(3):
    if slots[k]<f[i]:a[i]=True;slots[k]=e[i] if e[i]>=0 else 2147483647;break
 return a
# Each score estimated from decision-time inputs, never actual oracle label.
def load(m):
 r,q=get(m);v=np.load(O/f'tmp_life{m:02}.npz');e=np.load(W/'work'/f'exec{m:02}.npz');p=np.load(W/'work'/f'pred{m:02}.npz')['r1'];p=p[:,:,1]+4*p[:,:,0];p=(p-2)/4;out={'parent':p}
 for t in ['reference','native']:
  X=np.stack([v[f'{t}_{s}'] for s in range(2)],axis=1);out[t+'_path']=X@np.array([.4,.2,.25,.15,0]);out[t+'_economic']=X@np.array([.15,.1,.15,.1,.5]);
 out['cooperative']=.4*out['reference_path']+.6*out['native_economic'];out['mixed_authority']=np.column_stack([out['reference_path'][:,0],out['native_path'][:,1]]);out['parent_path']=.5*p+.5*out['cooperative'];return r,e,out
r,e,sc=load(5);idx=np.flatnonzero(r['kind']>0);idx=idx[np.r_[True,np.diff(r['f'][idx])!=0]];eligible=(r['t'][idx]-r['decision_t'][idx])<=2000;target=len(pd.read_csv(P/'AOVL30_reference_05.csv.gz').query('hold<=30000'))/eligible.sum();threshold={};cal=[]
for name,v in sc.items():
 threshold[name]=float(np.quantile(v.max(1)[idx][eligible],1-target));
(O/'lifecycle_selection.json').write_text(json.dumps(dict(calibration_month=5,target_reference30_count_ratio=target,thresholds=threshold),indent=2));rows=[];ports=[]
for m in range(1,10):
 r,e,sc=load(m);y=r['y'][:,:,0];good=(r['complete']==1)&(r['gap']<=2000);ex=(y[:,0]>0)^(y[:,1]>0);truth=y[:,1]>0;rr=np.arange(len(r));idx=np.flatnonzero(r['kind']>0);idx=idx[np.r_[True,np.diff(r['f'][idx])!=0]];eligible=(r['t'][idx]-r['decision_t'][idx])<=2000
 for name,v in sc.items():
  s=(v[:,1]>v[:,0]).astype('i4');peak=y[rr,s];reg=y.max(1)-peak
  for k in range(3):
   for cohort,mask in [('all',np.ones(len(r),bool)),('buy_only',~truth),('sell_only',truth),('high_value',y.max(1)>=400)]:
    a=good&ex&(r['kind']==k)&mask;rows.append(dict(month=m,model=name,kind=k,cohort=cohort,n=int(a.sum()),correct=int((s[a]==truth[a]).sum()),regret_cents=int(reg[a].sum(dtype='float64'))))
  ff=r['f'][idx];ee=e['e'][rr,s,1][idx];net=e['net'][rr,s,1][idx];dur=e['duration'][rr,s,1][idx]
  for arm,ok in [('all',eligible),('may_volume_diagnostic',eligible&(v.max(1)[idx]>=threshold[name]))]:
   a=book(ff,ee,ok);c=a&(ee>=0);n=net[c].astype('i8');ports.append(dict(month=m,model=name,arm=arm,closed=int(c.sum()),net_cents=int(n.sum()),wins=int((n>0).sum()),late=int((dur[c]>30000).sum()),unclosed=int((a&~c).sum())))
 print('life grade',m,flush=True)
a=pd.DataFrame(rows);b=pd.DataFrame(ports);a.to_csv(O/'lifecycle_directional_monthly.csv',index=False);b.to_csv(O/'lifecycle_execution_monthly.csv',index=False)
for label,lo in [('all',1),('frozen',6)]:
 d=a[a.month>=lo].groupby(['model','kind','cohort']).sum(numeric_only=True).drop(columns='month').reset_index();d['accuracy']=d.correct/d.n;d.to_csv(O/f'lifecycle_directional_{label}.csv',index=False);p=b[b.month>=lo].groupby(['model','arm']).sum(numeric_only=True).drop(columns='month').reset_index();p['win_rate']=p.wins/p.closed;p.to_csv(O/f'lifecycle_execution_{label}.csv',index=False);print(label,d[d.cohort=='all'].pivot(index='model',columns='kind',values='accuracy').to_string());print(p.to_string(index=False))

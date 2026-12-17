"""Independent opportunity rank and competing-direction authority using preserved fusion features."""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','2');os.environ.setdefault('OMP_NUM_THREADS','2')
import numpy as np,pandas as pd,json,joblib
from pathlib import Path
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from numba import njit
O=Path(__file__).parent;W=Path('/tmp/aovl2/work');C=Path('/tmp/aovl4')
D=np.dtype([('id','<i8'),('t','<i8'),('decision_t','<i8'),('f','<i4'),('kind','<i4'),('complete','<i4'),('gap','<i4'),('y','<f4',(2,12)),('x','<f4',(228,))]);cut=int(np.datetime64('2026-05-21T00:00:00').astype('datetime64[ms]').astype('int64'))
@njit
def schedule(t,decision,fill,eligible):
 # Explicit pending-slot reservation and observed fill expiry. For this entry-only stress,
 # a filled slot is reserved 30s; no actual closing quote is claimed.
 slots=np.full(3,-1,np.int64);a=np.zeros(len(t),np.bool_);expired=0;blocked=0
 for i in range(len(t)):
  if not eligible[i]:continue
  j=-1
  for k in range(3):
   if slots[k]<decision[i]:j=k;break
  if j<0:blocked+=1;continue
  if fill[i]-decision[i]>2000:slots[j]=decision[i]+2000;expired+=1;continue
  a[i]=True;slots[j]=fill[i]+30000
 return a,expired,blocked

def load(m):
 r=np.memmap(W/f'rows{m:02}.bin',D,'r');z=np.load(C/f'{m}.npz');i=np.flatnonzero(r['kind']>0);i=i[np.r_[True,np.diff(r['f'][i])!=0]];return r,z,z['x'],z['y'],z['v'],i
r,z,x,y,v,i=load(5);train=i[(r['decision_t'][i]<cut-32000)&v[i,1]&(r['t'][i]-r['decision_t'][i]<=2000)];cal=i[r['decision_t'][i]>=cut];heads=joblib.load(O/'fusion_models.joblib')
def fit(k,j):
 a=train;label=(y[a,:,j]>0);ex=label.sum(1)==1;a=a[ex];t=label[ex,1];m=make_pipeline(StandardScaler(),LogisticRegression(C=.03,max_iter=150));m.fit(x[a],t);return m,len(a)
if (O/'competing_heads.joblib').exists():
 h=joblib.load(O/'competing_heads.joblib');m15,m30,mlate=h['15'],h['30'],h['late'];n15,n30,nlate=[int(((y[train,:,j]>0).sum(1)==1).sum()) for j in [0,1,2]]
else:
 m15,n15=fit('15',0);m30,n30=fit('30',1);mlate,nlate=fit('late',2);joblib.dump({'15':m15,'30':m30,'late':mlate},O/'competing_heads.joblib')
def scores(z,x,decision_ordinal):
 p={k:np.column_stack([heads[s,k].predict_proba(x)[:,1] for s in range(2)]) for k in ['p15','p30','late','late50','late100','end15','end30']};r=np.arange(len(x));pdir=.2*m15.predict_proba(x)[:,1]+.3*m30.predict_proba(x)[:,1]+.5*mlate.predict_proba(x)[:,1];side=(pdir>.5).astype('i4');opp=.15*p['p15']+.25*p['late']+.35*p['late50']+.25*p['late100'];ev=opp[r,side];confidence=np.abs(pdir-.5)*2
 # Compare direct side competition to opportunity-only direction using identical opportunity family.
 s0=opp.argmax(1);a={'Economic_opportunity':(s0,opp[r,s0]),'Competing_opportunity':(side,ev),'Competing_certainty':(side,ev*(.6+.4*confidence)),'Competing_persistence':(side,.5*ev+.25*p['end15'][r,side]+.25*p['end30'][r,side])}
 # Fixed pseudo-random direction control from known decision quote ordinal; independent of ledger-row presence.
 control=(((decision_ordinal.astype(np.uint64)*np.uint64(2654435761))>>np.uint64(31))&np.uint64(1)).astype('i4')
 a['Ordinal_control']=(control,opp.max(1));return a
s=scores(z,x,r['f']-1);thresholds={};caldata=[]
for name,(side,sc) in s.items():
 thresholds[name]={str(k):float(np.quantile(sc[cal],1-k)) for k in [.5,.25,.1]};thresholds[name]['1.0']=-1e30
 for cov,th in thresholds[name].items():
  a=cal[sc[cal]>=th];sel=y[a,side[a],:];good=v[a,1];ex=((y[a,:,1]>0).sum(1)==1)&good;caldata.append(dict(model=name,coverage=cov,selected=len(a),late50=int(((sel[:,2]>=50)&good).sum()),exclusive=int(ex.sum()),correct=int((ex&(sel[:,1]>0)).sum()),late_positive=int(((sel[:,2]>0)&good).sum())))
caldf=pd.DataFrame(caldata);caldf.to_csv(O/'competing_calibration.csv',index=False)
# Predefined May selection criterion: equal weight to late $0.50 opportunity rate and exclusive correctness, fixed 25% diagnostic coverage.
q=caldf[(caldf.coverage=='0.25')&(caldf.model!='Ordinal_control')].copy();q['objective']=.5*q.late50/q.selected+.5*q.correct/q.exclusive;best=q.sort_values('objective',ascending=False).iloc[0].model
(O/'competing_selection.json').write_text(json.dumps({'fit_counts':{'15':n15,'30':n30,'late':nlate},'thresholds':thresholds,'may_selected':best,'coverage':'0.25','selection':'0.5 late50 per selection + 0.5 exclusive30 accuracy; research diagnostic only'},indent=2));print('selected on May',best,flush=True)
rows=[];detail=[]
for m in range(1,10):
 r,z,x,y,v,i=load(m);s=scores(z,x,r['f']-1)
 for name,(side,sc) in s.items():
  for cov,th in thresholds[name].items():
   ok=sc[i]>=th;f,expired,blocked=schedule(r['t'][i],r['decision_t'][i],r['t'][i],ok);a=i[f];sel=y[a,side[a],:];good=v[a,1];g15=v[a,0];ex=((y[a,:,1]>0).sum(1)==1)&good;ex15=((y[a,:,0]>0).sum(1)==1)&g15;exlate=((y[a,:,2]>0).sum(1)==1)&good;bestpeak=y[a,:,1].max(1);both=((y[a,:,1]>0).sum(1)==2)&good
   d=dict(month=m,model=name,coverage=cov,candidates=len(i),attempts=int(f.sum()+expired),selected=len(a),expired=expired,blocked=blocked,strict30=int(good.sum()),strict15=int(g15.sum()),buy=int((side[a]==0).sum()),sell=int((side[a]==1).sum()),p15=int(((sel[:,0]>0)&g15).sum()),p30=int(((sel[:,1]>0)&good).sum()),late=int(((sel[:,2]>0)&good).sum()),late50=int(((sel[:,2]>=50)&good).sum()),late100=int(((sel[:,2]>=100)&good).sum()),end15=int(((sel[:,3]>0)&g15).sum()),end30=int(((sel[:,4]>0)&good).sum()),exclusive=int(ex.sum()),correct=int((ex&(sel[:,1]>0)).sum()),exclusive15=int(ex15.sum()),correct15=int((ex15&(sel[:,0]>0)).sum()),exclusive_late=int(exlate.sum()),correct_late=int((exlate&(sel[:,2]>0)).sum()),both=int(both.sum()),neither=int(((bestpeak<=0)&good).sum()),regret_cents=int((bestpeak[good]-sel[good,1]).sum(dtype='int64')),peak_cents=int(sel[good,1].sum(dtype='int64')),late_peak_cents=int(sel[good,2].sum(dtype='int64')))
   for k in range(2):
    mask=ex&(y[a,k,1]>0);d[f'exclusive_{k}']=int(mask.sum());d[f'correct_{k}']=int((mask&(side[a]==k)).sum())
   rows.append(d)
   if name==best and cov=='0.25':
    detail.append(pd.DataFrame({'month':m,'decision_ms':r['decision_t'][a],'fill_ms':r['t'][a],'fill_ordinal_zero_based':r['f'][a],'side':np.where(side[a]==0,'BUY','SELL'),'entry_score':sc[a],'strict15':g15,'strict30':good,'buy_peak15_cents':y[a,0,0],'sell_peak15_cents':y[a,1,0],'buy_peak30_cents':y[a,0,1],'sell_peak30_cents':y[a,1,1],'selected_peak15to30_cents':sel[:,2],'selected_asof15_cents':sel[:,3],'selected_asof30_cents':sel[:,4]}))
 print('competing graded',m,flush=True)
a=pd.DataFrame(rows);a.to_csv(O/'competing_monthly.csv',index=False);pd.concat(detail).to_csv(O/'may_selected_trade_entries.csv.gz',index=False,compression={'method':'gzip','compresslevel':4})
for scope,lo in [('all',1),('frozen',6)]:
 g=a[a.month>=lo].groupby(['model','coverage']).sum(numeric_only=True).drop(columns='month').reset_index()
 for col in ['p15','p30','late','late50','late100','end15','end30']:g[col+'_rate']=g[col]/g.selected
 g['exclusive_acc']=g.correct/g.exclusive;g['exclusive15_acc']=g.correct15/g.exclusive15;g['exclusive_late_acc']=g.correct_late/g.exclusive_late;g['buy_acc']=g.correct_0/g.exclusive_0;g['sell_acc']=g.correct_1/g.exclusive_1;g.to_csv(O/f'competing_{scope}.csv',index=False)
 print(scope,g[g.coverage=='0.25'][['model','selected','p15_rate','p30_rate','late_rate','late50_rate','exclusive_acc','buy_acc','sell_acc']].to_string(index=False),flush=True)

import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='4'
import numpy as np,pandas as pd,joblib,json
from pathlib import Path
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from numba import njit
O=Path(__file__).parent;T=Path('/tmp/aovl5');V=Path('/mnt/data/AOVL30_v4');cut=int(np.datetime64('2026-05-21','ms').astype('int64'));D=np.dtype([('decision','<i8'),('fill','<i8'),('ordinal','<i4'),('ready','<i4'),('strict15','<i4'),('strict30','<i4'),('x','<f4',(105,)),('y','<i4',(2,5))],align=True)
clocks=['1s','3s','quote_event'];th0=json.loads((V/'competing_selection.json').read_text())['thresholds']['Competing_opportunity'];a0=joblib.load(O/'authority.joblib')
def load(m,k):
 a=dict(np.load(T/f'pred{m}.npz'));r=np.memmap(T/f'trans{m:02}-{k}.bin',D,'r');assert len(r)==len(a['dt']);return a,r
def basis(a,r):
 # Signal-time specialist outputs are frozen at origin, not recomputed with future values.
 x=np.column_stack([a['base'],a['diff'],a['ps'],a['opp'],a['context'],r['x'],np.log1p(np.maximum(0,r['decision']-a['dt']))]);return np.nan_to_num(x,nan=0,posinf=0,neginf=0)
@njit
def schedule(t,dt,f):
 slots=np.full(3,-1,np.int64);a=np.zeros(len(t),np.bool_);expired=0;blocked=0;last=-1
 for i in range(len(t)):
  if f[i]==last:continue
  last=f[i];j=-1
  for k in range(3):
   if slots[k]<dt[i]:j=k;break
  if j<0:blocked+=1;continue
  if t[i]-dt[i]>2000:slots[j]=dt[i]+2000;expired+=1;continue
  a[i]=True;slots[j]=t[i]+30000
 return a,expired,blocked
models={};thresholds={};fitreceipt=[]
if (O/'transition_heads.joblib').exists():models=joblib.load(O/'transition_heads.joblib')
else:
 for k,clock in enumerate(clocks):
  a,r=load(5,k);x=basis(a,r);y=r['y'];valid=(r['ready']==1)&(r['strict30']==1)&(r['fill']-r['decision']<=2000);tr=(a['dt']<cut-40000)&valid;sc=StandardScaler().fit(x[tr]);X=np.clip(sc.transform(x),-6,6);heads={}
  for h in ['ex30','exlate','buy50','sell50']:
   j=2 if h!='ex30' else 1;mask=tr.copy();target=y[:,1,j]>0
   if h.startswith('ex'):mask&=((y[:,:,j]>0).sum(1)==1)
   else:target=y[:,int(h=='sell50'),2]>=50
   mdl=LogisticRegression(C=.015,max_iter=120).fit(X[mask],target[mask]);heads[h]=mdl;fitreceipt.append(dict(clock=clock,head=h,n=int(mask.sum())))
  models[clock]=(sc,heads)
  print('fit',clock,flush=True)
 joblib.dump(models,O/'transition_heads.joblib');pd.DataFrame(fitreceipt).to_csv(O/'transition_fit.csv',index=False)
def score(a,r,clock):
 x=basis(a,r);sc,heads=models[clock];X=np.clip(sc.transform(x),-6,6);logits=X@np.column_stack([heads[h].coef_[0] for h in heads])+np.array([heads[h].intercept_[0] for h in heads]); pp=1/(1+np.exp(-np.clip(logits,-40,40)));p={h:pp[:,j] for j,h in enumerate(heads)};n=np.arange(len(r));old=(a['base']>.5).astype(int);oldopp=a['opp'][n,old];d=(.6*p['ex30']+.4*p['exlate']>.5).astype(int);ev=np.column_stack([p['buy50'],p['sell50']]);e=ev.argmax(1);combined=.6*oldopp+.4*ev[n,d];return {'Parent_direction':(old,oldopp),'Transition_direction':(d,oldopp),'Economic_direction':(e,oldopp),'Transition_joint':(d,combined)}
for k,clock in enumerate(clocks):
 a,r=load(5,k);ss=score(a,r,clock);cal=(a['dt']>=cut)&(r['ready']==1)
 for name,(side,op) in ss.items():thresholds[clock,name]={c:(float(np.quantile(op[cal],1-float(c))) if name=='Transition_joint' else float(th0[c])) for c in ['0.1','0.25','0.5']};thresholds[clock,name]['1.0']=-1e30

def grade(a,r,ss,clock,m,scope):
 out=[];pop=np.ones(len(a['dt']),bool) if scope=='full' else a['dt']>=cut;y=r['y'];ready=r['ready']==1
 for name,(side,op) in ss.items():
  for cov,th in thresholds[clock,name].items():
   proposed=pop&(op>=th);ix=np.flatnonzero(proposed&ready);ix=ix[np.argsort(r['ordinal'][ix],kind='stable')];f,exp,blk=schedule(r['fill'][ix],r['decision'][ix],r['ordinal'][ix]);i=ix[f];s=y[i,side[i],:];g=r['strict30'][i]==1;g15=r['strict15'][i]==1;ex=((y[i,:,1]>0).sum(1)==1)&g;el=((y[i,:,2]>0).sum(1)==1)&g
   d=dict(scope=scope,month=m,clock=clock,model=name,coverage=cov,proposed=int(proposed.sum()),ready=len(ix),selected=len(i),expired=exp,blocked=blk,strict30=int(g.sum()),p15=int(((s[:,0]>0)&g15).sum()),p30=int(((s[:,1]>0)&g).sum()),late=int(((s[:,2]>0)&g).sum()),late50=int(((s[:,2]>=50)&g).sum()),late100=int(((s[:,2]>=100)&g).sum()),end15=int(((s[:,3]>0)&g15).sum()),end30=int(((s[:,4]>0)&g).sum()),exclusive=int(ex.sum()),correct=int((ex&(s[:,1]>0)).sum()),exclusive_late=int(el.sum()),correct_late=int((el&(s[:,2]>0)).sum()),regret=int((y[i,:,1].max(1)[g]-s[g,1]).sum(dtype='int64')),peak=int(s[g,1].sum(dtype='int64')),delay_ms_sum=int((r['decision'][i]-a['dt'][i]).sum()))
   for si in range(2):mask=ex&(y[i,si,1]>0);d[f'exclusive_{si}']=int(mask.sum());d[f'correct_{si}']=int((mask&(side[i]==si)).sum())
   out.append(d)
 return out
cal=[]
for k,clock in enumerate(clocks):
 a,r=load(5,k);cal+=grade(a,r,score(a,r,clock),clock,5,'May_heldout')
q=pd.DataFrame(cal);q['objective']=.5*q.late50/q.selected+.5*q.correct/q.exclusive;q.to_csv(O/'transition_calibration.csv',index=False);sel=q[q.coverage=='0.25'].sort_values('objective',ascending=False).iloc[0];(O/'transition_selection.json').write_text(json.dumps(dict(clock=sel.clock,model=sel.model,thresholds={f'{k[0]}:{k[1]}':v for k,v in thresholds.items()},objective='same v4 equal weight late50 and exclusive accuracy, May held-out'),indent=2));print('May selected',sel.clock,sel.model,flush=True)
rows=pd.read_csv(O/'transition_monthly.csv').assign(coverage=lambda d:d.coverage.astype(str)).to_dict('records') if (O/'transition_monthly.csv').exists() else [];qa=[];done={r['month'] for r in rows}
for m in [6,7,8,9,1,2,3,4,5]:
 if m in done:
  for k,clock in enumerate(clocks):
   a,r=load(m,k);qa.append(dict(month=m,clock=clock,origins=len(r),ready=int(r['ready'].sum()),strict30=int(r['strict30'].sum())))
  continue
 for k,clock in enumerate(clocks):
  a,r=load(m,k);rows+=grade(a,r,score(a,r,clock),clock,m,'full');qa.append(dict(month=m,clock=clock,origins=len(r),ready=int(r['ready'].sum()),strict30=int(r['strict30'].sum())))
 pd.DataFrame(rows).to_csv(O/'transition_monthly.csv',index=False);print('grade',m,flush=True)
q=pd.DataFrame(rows);pd.DataFrame(qa).to_csv(O/'transition_population.csv',index=False)
for name,lo in [('all',1),('frozen',6)]:
 a=q[q.month>=lo].groupby(['clock','model','coverage']).sum(numeric_only=True).drop(columns='month').reset_index()
 for k in ['p15','p30','late','late50','late100','end15','end30']:a[k+'_rate']=a[k]/a.selected
 a['exclusive_acc']=a.correct/a.exclusive;a['exclusive_late_acc']=a.correct_late/a.exclusive_late;a['buy_acc']=a.correct_0/a.exclusive_0;a['sell_acc']=a.correct_1/a.exclusive_1;a['avg_delay_ms']=a.delay_ms_sum/a.selected;a.to_csv(O/f'transition_{name}.csv',index=False);print(name,a[a.coverage=='0.25'][['clock','model','selected','p30_rate','late50_rate','exclusive_acc','buy_acc','sell_acc']].to_string(index=False),flush=True)

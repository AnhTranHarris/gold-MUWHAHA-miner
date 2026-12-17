"""Entry-only evaluation using preserved AOVL specialists; no optimized exits."""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','2');os.environ.setdefault('OMP_NUM_THREADS','2')
import numpy as np,pandas as pd,json,sys
from pathlib import Path
from numba import njit
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
import joblib
P=Path('/mnt/data/AOVL30_v2');V=Path('/mnt/data/AOVL30_v3');W=Path('/tmp/aovl2');O=Path(__file__).parent
D=np.dtype([('id','<i8'),('t','<i8'),('decision_t','<i8'),('f','<i4'),('kind','<i4'),('complete','<i4'),('gap','<i4'),('y','<f4',(2,12)),('x','<f4',(228,))]); QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
# Exact preserved online-memory code, imported without its original grading driver.
exec('@njit\ndef digit'+(P/'online.py').read_text().split('@njit\ndef digit')[1].split('rows={};mem={}')[0])
@njit
def paths(t,b,a,f):
 n=len(f);z=np.full((n,2,5),-100000,np.int32);v=np.zeros((n,2),np.bool_)
 for i in range(n):
  k=f[i];t0=t[k];j=k+1;last=k;gap=0;done15=False
  while j<len(t) and t[j]<=t0+30000:
   gap=max(gap,t[j]-t[j-1]);
   if not done15 and t[j]>t0+15000:
    v[i,0]=gap<=2000 and last>k;done15=True
   for s in range(2):
    mark=b[j]-a[k]-2 if s==0 else b[k]-a[j]-2
    z[i,s,1]=max(z[i,s,1],mark)
    if t[j]<=t0+15000:z[i,s,0]=max(z[i,s,0],mark);z[i,s,3]=mark
    if t[j]>=t0+15000:z[i,s,2]=max(z[i,s,2],mark)
    z[i,s,4]=mark
   last=j;j+=1
  if j<len(t):
   gap=max(gap,t[j]-t[j-1]);v[i,1]=gap<=2000 and last>k
   if not done15:v[i,0]=gap<=2000 and last>k and t[j]>t0+15000
 return z,v
@njit
def schedule(t):
 slots=np.full(3,-1,np.int64);a=np.zeros(len(t),np.bool_)
 for i in range(len(t)):
  for j in range(3):
   if slots[j]<t[i]:a[i]=True;slots[j]=t[i]+30000;break
 return a
def pair(z,ext,h):return np.column_stack([z[f'{ext}_{h}_{s}'] for s in range(2)])
def get(m):
 r=np.memmap(W/'work'/f'rows{m:02}.bin',D,'r');q=np.memmap(W/'raw'/f'month{m:02}.bin',QT,'r');p=np.load(W/'work'/f'pred{m:02}.npz');z=np.load(V/f'tmp_scores{m:02}.npz');l=np.load(V/f'tmp_life{m:02}.npz');e=np.load(W/'work'/f'exec{m:02}.npz')
 a=p['r1'];b=p['r2'];c=p['r3'];r1=a[:,:,1]+4*a[:,:,0];r2=b[:,:,1]+4*b[:,:,0];r3=c.max(2)+4*r2
 mm=memory(*[np.ascontiguousarray(r[k]) for k in ['t','decision_t','f','kind','complete','gap','x','y']],np.ascontiguousarray(e['net'][:,:,1]),np.ascontiguousarray(e['duration'][:,:,1]));r4=r1+.125*(mm[:,:,1]+4*mm[:,:,0])
 sc={'R1':r1,'R2':r2,'R3':r3,'R4':r4,'R5A':pair(z,False,'ledger'),'R5B':pair(z,True,'ledger'),'R5B_imitation':pair(z,True,'imitation'),'R5B_native':pair(z,True,'native')}
 sc['R5A_calibrated']=np.column_stack([.4*z['False_ledger_0']+.2*z['False_imitation_0']+.25*z['False_native_0']+.15*(z['False_economic_0']+1)/2,z['False_ledger_1']]);sc['R5C']=np.column_stack([z['True_ledger_0'],z['True_native_1']]);d=.5*(r1[:,1]-r1[:,0])+.5*5.75248384475708*(sc['R5C'][:,1]-sc['R5C'][:,0]);sc['R5D']=np.column_stack([-d/2,d/2])
 for k in ['reference','native']:
  x=np.stack([l[f'{k}_{s}'] for s in range(2)],axis=1);sc[k+'_path']=x@np.array([.4,.2,.25,.15,0]);sc[k+'_economic']=x@np.array([.15,.1,.15,.1,.5])
 sc['R5E_coop']=.4*sc['reference_path']+.6*sc['native_economic'];sc['R5E_mixed']=np.column_stack([sc['reference_path'][:,0],sc['native_path'][:,1]]);sc['R5E_parent']=.5*(r1-2)/4+.5*sc['R5E_coop']
 x=np.column_stack([a.reshape(-1,4),b.reshape(-1,4),c.reshape(-1,4),mm.reshape(-1,6),*[z[k] for k in sorted(z.files)],*[l[k] for k in sorted(l.files)],*[v for v in sc.values()],r['x'][:,[8,9,11,24,25,27,40,41,43,72,73,75,120,121,123,152,153,155,184,185,187,208,209,210,211,212,213,214,215,216,217,218,219,220,221,222,223,224,225,226,227]]]).astype('f4');x=np.nan_to_num(x,nan=0,posinf=0,neginf=0)
 y,v=paths(q['t'],q['b'],q['a'],np.ascontiguousarray(r['f']));strict=(r['complete']==1)&(r['gap']<=2000);assert np.array_equal(y[strict,:,1],r['y'][strict,:,0]);assert np.array_equal(v[:,1],strict)
 return r,sc,x,y,v
def native(r):
 i=np.flatnonzero(r['kind']>0);return i[np.r_[True,np.diff(r['f'][i])!=0]]
cache=Path('/tmp/aovl4');cache.mkdir(exist_ok=True)
for m in range(1,10):
 if not (cache/f'{m}.npz').exists():
  r,sc,x,y,v=get(m);np.savez(cache/f'{m}.npz',x=x,y=y,v=v,**sc);print('cached',m,len(r),flush=True)
def load(m):
 r=np.memmap(W/'work'/f'rows{m:02}.bin',D,'r');z=np.load(cache/f'{m}.npz');return r,z,z['x'],z['y'],z['v']
r,z,x,y,v=load(5);names=[k for k in z.files if k not in ['x','y','v']];ix=native(r);cut=np.datetime64('2026-05-21T00:00:00').astype('datetime64[ms]').astype('int64');train=ix[(r['decision_t'][ix]<cut-32000)&v[ix,1]&(r['t'][ix]-r['decision_t'][ix]<=2000)];cal=ix[(r['decision_t'][ix]>=cut)&(r['t'][ix]-r['decision_t'][ix]<=2000)];assert len(train)>0 and len(cal)>0
models={};targets={'p15':(0,0),'p30':(1,0),'late':(2,0),'late50':(2,49),'late100':(2,99),'end15':(3,0),'end30':(4,0)}
if (O/'fusion_models.joblib').exists():models=joblib.load(O/'fusion_models.joblib')
else:
 for s in range(2):
  for n,(j,h) in targets.items():
   model=make_pipeline(StandardScaler(),LogisticRegression(C=.03,max_iter=150,solver='lbfgs'));model.fit(x[train],y[train,s,j]>h);models[s,n]=model
 joblib.dump(models,O/'fusion_models.joblib')
print('fit',len(train),len(cal),x.shape[1],flush=True)
def fusion(x):return {n:np.column_stack([models[s,n].predict_proba(x)[:,1] for s in range(2)]) for n in targets}
def candidates(z,p):
 sc={k:z[k] for k in names};sc['Fusion_positive']=.25*p['p15']+.25*p['p30']+.5*p['late'];sc['Fusion_economic']=.15*p['p15']+.25*p['late']+.35*p['late50']+.25*p['late100'];sc['Fusion_persistent']=.15*p['p15']+.3*p['late50']+.3*p['end15']+.25*p['end30'];return sc
p=fusion(x);sc=candidates(z,p);thresholds={};calrows=[]
for n,s in sc.items():
 side=np.argmax(s,axis=1);conf=s[np.arange(len(r)),side];thresholds[n]={str(k):float(np.quantile(conf[cal],1-k)) for k in [.5,.25,.1]};thresholds[n]['1.0']=-1e30
 for k,th in thresholds[n].items():
  i=cal[conf[cal]>=th];g=v[i,1];sel=y[i,side[i],:];ex=((y[i,:,1]>0).sum(1)==1)&g;calrows.append(dict(model=n,coverage=k,n=len(i),strict=int(g.sum()),late50=int(((sel[:,2]>=50)&g).sum()),late_positive=int(((sel[:,2]>0)&g).sum()),exclusive=int(ex.sum()),correct=int((ex&(sel[:,1]>0)).sum())))
pd.DataFrame(calrows).to_csv(O/'may_calibration.csv',index=False);(O/'calibration.json').write_text(json.dumps({'fit_n':len(train),'cal_n':len(cal),'cut':str(np.datetime64(int(cut),'ms')),'thresholds':thresholds},indent=2))
rows=[];side_rows=[]
for m in range(1,10):
 r,z,x,y,v=load(m);p=fusion(x);sc=candidates(z,p);ix=native(r);eligible=(r['t']-r['decision_t'])<=2000;allidx={'reference':np.flatnonzero(r['kind']==0),'clock':np.flatnonzero(r['kind']==1),'event':np.flatnonzero(r['kind']==2),'native_union':ix}
 for n,s in sc.items():
  side=np.argmax(s,axis=1);conf=s[np.arange(len(r)),side];sel=y[np.arange(len(r)),side,:]
  for k,th in thresholds[n].items():
   for pop,idx in allidx.items():
    i=idx[(conf[idx]>=th)&eligible[idx]]
    for book in (['unrestricted','3slot_30s'] if pop=='native_union' else ['unrestricted']):
     j=i if book=='unrestricted' else i[schedule(r['t'][i])];g=v[j,1];g15=v[j,0];ss=sel[j];best=y[j,:,1].max(1);ex=(y[j,:,1]>0).sum(1)==1;ex15=(y[j,:,0]>0).sum(1)==1;exlate=(y[j,:,2]>0).sum(1)==1
     d=dict(month=m,model=n,coverage=k,population=pop,book=book,candidates=len(idx),selected=len(j),strict30=int(g.sum()),strict15=int(g15.sum()),available=int(((best>0)&g).sum()),positive15=int(((ss[:,0]>0)&g15).sum()),positive30=int(((ss[:,1]>0)&g).sum()),positive15to30=int(((ss[:,2]>0)&g).sum()),late50=int(((ss[:,2]>=50)&g).sum()),late100=int(((ss[:,2]>=100)&g).sum()),end15_positive=int(((ss[:,3]>0)&g15).sum()),end30_positive=int(((ss[:,4]>0)&g).sum()),exclusive30=int((ex&g).sum()),correct30=int((ex&g&(ss[:,1]>0)).sum()),exclusive15=int((ex15&g15).sum()),correct15=int((ex15&g15&(ss[:,0]>0)).sum()),exclusive_late=int((exlate&g).sum()),correct_late=int((exlate&g&(ss[:,2]>0)).sum()),both=int((((y[j,:,1]>0).sum(1)==2)&g).sum()),best_side=int(((ss[:,1]==best)&g).sum()),regret_cents=int((best[g]-ss[g,1]).sum(dtype='int64')),peak_cents=int(ss[g,1].sum(dtype='int64')),late_peak_cents=int(ss[g,2].sum(dtype='int64')));rows.append(d)
     if pop=='native_union' and book=='3slot_30s':
      for si in range(2):
       a=side[j]==si;truth=ex&(y[j,si,1]>0)&g;side_rows.append(dict(month=m,model=n,coverage=k,side=['BUY','SELL'][si],selected=int(a.sum()),strict=int((a&g).sum()),positive_late=int((a&g&(ss[:,2]>0)).sum()),exclusive_truth=int(truth.sum()),exclusive_correct=int((truth&a).sum())))
 print('graded',m,flush=True)
a=pd.DataFrame(rows);a.to_csv(O/'monthly.csv',index=False);pd.DataFrame(side_rows).to_csv(O/'side_monthly.csv',index=False)
for label,lo in [('all',1),('frozen',6)]:
 t=a[a.month>=lo].groupby(['model','coverage','population','book']).sum(numeric_only=True).drop(columns='month').reset_index()
 for col in ['positive15','positive30','positive15to30','late50','late100','end15_positive','end30_positive']:t[col+'_rate']=t[col]/t.selected
 t['exclusive_accuracy']=t.correct30/t.exclusive30;t['exclusive15_accuracy']=t.correct15/t.exclusive15;t['exclusive_late_accuracy']=t.correct_late/t.exclusive_late;t['opportunity_capture']=t.positive30/t.available;t['avg_regret_cents']=t.regret_cents/t.strict30;t.to_csv(O/f'{label}.csv',index=False)
 print(label,t[(t.population=='native_union')&(t.book=='3slot_30s')&(t.coverage=='0.25')][['model','selected','positive15_rate','positive30_rate','positive15to30_rate','late50_rate','exclusive_accuracy']].to_string(index=False),flush=True)

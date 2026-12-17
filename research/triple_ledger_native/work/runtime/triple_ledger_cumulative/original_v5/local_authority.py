"""Fourth evidence expansion: regime-local paired economic authority on every native outcome."""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='4'
import numpy as np,pandas as pd,joblib,json
from pathlib import Path
from sklearn.cluster import MiniBatchKMeans
from sklearn.preprocessing import StandardScaler
from numba import njit
O=Path(__file__).parent;T=Path('/tmp/aovl5');V=Path('/mnt/data/AOVL30_v4');cut=int(np.datetime64('2026-05-21','ms').astype('int64'));th=json.loads((V/'competing_selection.json').read_text())['thresholds']['Competing_opportunity'];au=joblib.load(O/'authority.joblib')
def get(m):return dict(np.load(T/f'pred{m}.npz'))
def basis(a):
 p=a['ps'];return np.column_stack([a['base'],a['diff'],p[:,:3],p[:,4]-p[:,3],a['opp'][:,1]-a['opp'][:,0]])
def xraw(a,m):
 seq=np.memmap(T/f'seq{m:02}.bin','f4','r').reshape(-1,210);sel=np.array([k*35+j for k in [0,1,2,3,4,5] for j in [0,3,5,8,9,11,12,13,16,22,23,24,25]]);return np.column_stack([basis(a),a['context'],seq[a['i']][:,sel]])
def targets(y):
 # Model each side's actual opportunity scores, including both-profitable cases and adverse paths.
 # Robust monotone utility, quote cents; no realized hindsight profits.
 return np.stack([.35*(y[:,:,1]>0)+.25*(y[:,:,2]>0)+.25*np.tanh(y[:,:,2]/100)+.15*np.tanh(y[:,:,4]/100), .6*np.tanh(y[:,:,1]/100)+.4*np.tanh(y[:,:,2]/100)],axis=2).reshape(-1,4)
def ridge(X,Y,l):
 A=X.T@X+np.eye(X.shape[1])*l;return np.linalg.solve(A,X.T@Y)
a=get(5);valid=a['v'][:,1]&(a['t']-a['dt']<=2000);tr=(a['dt']<cut-32000)&valid;cal=a['dt']>=cut;sc=StandardScaler().fit(xraw(a,5)[tr]);
def feat(a,m):
 X=np.clip(sc.transform(xraw(a,m)),-5,5);return np.column_stack([np.ones(len(X)),X])
X=feat(a,5);y=a['y'];Y=targets(y);N=32
# Learn geometry-based prototypes without using outcome labels; separate local utility functions.
kmeans=MiniBatchKMeans(n_clusters=N,batch_size=2048,n_init=3,max_iter=40,random_state=275).fit(X[tr,1:]);groups=kmeans.predict(X[:,1:]);w=ridge(X[tr],Y[tr],300.);local=np.empty((N,X.shape[1],4));counts=[]
for j in range(N):
 i=tr&(groups==j);local[j]=w+ridge(X[i],Y[i]-X[i]@w,500.);counts.append(int(i.sum()))
joblib.dump(dict(scaler=sc,clusters=kmeans,global_coef=w,local_coef=local,counts=counts),O/'local_authority.joblib')
@njit
def online(pred,t,dt,valid,truth,grp):
 n=len(t);res=np.zeros((32,4));cnt=np.zeros(32);out=pred.copy();j=0
 for i in range(n):
  while j<i and t[j]+32000<=dt[i]:
   if valid[j]:
    g=grp[j];cnt[g]=.985*cnt[g]+1;res[g]=.985*res[g]+truth[j]-pred[j]
   j+=1
  g=grp[i];out[i]=pred[i]+res[g]/(cnt[g]+30)
 return out
@njit
def schedule(t,dt,eligible):
 slots=np.full(3,-1,np.int64);a=np.zeros(len(t),np.bool_)
 for i in range(len(t)):
  if not eligible[i]:continue
  j=-1
  for k in range(3):
   if slots[k]<dt[i]:j=k;break
  if j<0:continue
  if t[i]-dt[i]>2000:slots[j]=dt[i]+2000;continue
  a[i]=True;slots[j]=t[i]+30000
 return a
def score(a,m):
 X=feat(a,m);g=kmeans.predict(X[:,1:]);p=np.empty((len(X),4));globalp=X@w
 for j in range(N):i=g==j;p[i]=X[i]@local[j]
 valid=a['v'][:,1]&(a['t']-a['dt']<=2000);p2=online(p,a['t'],a['dt'],valid,targets(a['y']),g);z=basis(a);prob=au['fit']['Static_fusion'].predict_proba(np.clip(au['scaler'].transform(z),-6,6))[:,1];r=np.arange(len(X));s0=(a['base']>.5).astype(int);opp=a['opp'][r,s0]
 def delta(p):return .65*(p[:,2]-p[:,0])+.35*(p[:,3]-p[:,1])
 d=delta(p);d2=delta(p2);dg=delta(globalp);return {'Parent':s0,'Global_economic':(dg>0).astype(int),'Local_economic':(d>0).astype(int),'Adaptive_local':(d2>0).astype(int),'Economic_cooperation':((d2+.35*(prob-.5))>0).astype(int)},opp,p,g,p2

def grade(a,m,scope):
 models,opp,p,g,p2=score(a,m);y=a['y'];v=a['v'];rows=[];ix=np.arange(len(y)) if scope=='full' else np.flatnonzero(a['dt']>=cut)
 for cov,t in th.items():
  i=ix[schedule(a['t'][ix],a['dt'][ix],opp[ix]>=t)];strict=v[i,1];g15=v[i,0];ex=((y[i,:,1]>0).sum(1)==1)&strict;el=((y[i,:,2]>0).sum(1)==1)&strict
  for k,side in models.items():
   s=y[i,side[i]];d=dict(month=m,model=k,scope=scope,coverage=cov,selected=len(i),strict30=int(strict.sum()),p15=int(((s[:,0]>0)&g15).sum()),p30=int(((s[:,1]>0)&strict).sum()),late=int(((s[:,2]>0)&strict).sum()),late50=int(((s[:,2]>=50)&strict).sum()),late100=int(((s[:,2]>=100)&strict).sum()),end15=int(((s[:,3]>0)&g15).sum()),end30=int(((s[:,4]>0)&strict).sum()),exclusive=int(ex.sum()),correct=int((ex&(s[:,1]>0)).sum()),exclusive_late=int(el.sum()),correct_late=int((el&(s[:,2]>0)).sum()),regret=int((y[i,:,1].max(1)[strict]-s[strict,1]).sum(dtype='int64')))
   for si in range(2):z=ex&(y[i,si,1]>0);d[f'exclusive_{si}']=int(z.sum());d[f'correct_{si}']=int((z&(side[i]==si)).sum())
   rows.append(d)
 n=4000;v=a['v'][:,1]&(a['t']-a['dt']<=2000);assert np.array_equal(p2[:n],online(p[:n],a['t'][:n],a['dt'][:n],v[:n],targets(y[:n]),g[:n]));return rows
cal=pd.DataFrame(grade(a,5,'May_heldout'));cal['objective']=.5*cal.late50/cal.selected+.5*cal.correct/cal.exclusive;cal.to_csv(O/'local_calibration.csv',index=False);choice=cal[cal.coverage=='0.25'].sort_values('objective',ascending=False).iloc[0].model;(O/'local_selection.json').write_text(json.dumps(dict(selected=choice,clusters=N,counts=counts,fit_rows=int(tr.sum())),indent=2));print('selected',choice,flush=True)
rows=[]
for m in [6,7,8,9,1,2,3,4,5]:rows+=grade(get(m),m,'full');pd.DataFrame(rows).to_csv(O/'local_monthly.csv',index=False);print('grade',m,flush=True)
q=pd.DataFrame(rows)
for name,lo in [('all',1),('frozen',6)]:
 a=q[q.month>=lo].groupby(['model','coverage']).sum(numeric_only=True).drop(columns='month').reset_index()
 for k in ['p15','p30','late','late50','late100','end15','end30']:a[k+'_rate']=a[k]/a.selected
 a['exclusive_acc']=a.correct/a.exclusive;a['exclusive_late_acc']=a.correct_late/a.exclusive_late;a['buy_acc']=a.correct_0/a.exclusive_0;a['sell_acc']=a.correct_1/a.exclusive_1;a.to_csv(O/f'local_{name}.csv',index=False);print(name,a[a.coverage=='0.25'][['model','selected','p30_rate','late50_rate','exclusive_acc','buy_acc','sell_acc']].to_string(index=False),flush=True)

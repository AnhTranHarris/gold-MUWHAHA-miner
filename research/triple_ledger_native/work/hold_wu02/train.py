"""Prefix-only, prior-month frozen research learners. No trading authority.
Three escalating designs: benefit-only, asymmetric profit/loss risk, and
independent previously held-out regime support. Each evaluates all held-out
eligible groups; no outcome-selected trades or same-month refit.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
import numpy as np, json,time,joblib
from pathlib import Path
from lightgbm import LGBMClassifier,LGBMRegressor
D=Path(__file__).resolve().parent
PARAM=dict(n_estimators=55,max_depth=4,num_leaves=15,min_child_samples=40,learning_rate=.06,reg_lambda=3.,verbosity=-1,n_jobs=4,random_state=5502)
class Constant:
 def __init__(self,v):self.v=float(v)
 def predict(self,x):return np.full(len(x),self.v)
 def predict_proba(self,x):return np.tile([1-self.v,self.v],(len(x),1))
def classifier(x,y,w=None):
 if len(np.unique(y))<2:return Constant(np.mean(y))
 a=LGBMClassifier(**PARAM);a.fit(x,y,sample_weight=w);return a
def regression(x,y,w=None):
 if len(np.unique(y))<2:return Constant(np.mean(y))
 a=LGBMRegressor(**PARAM);a.fit(x,y,sample_weight=w);return a
def pred(a,x):
 if isinstance(a,Constant):return a.predict(x)
 # Native LightGBM predictor; input is fixed numeric schema.
 return a.booster_.predict(x,num_threads=1)
def group_arrays(g,fixed):
 st=np.r_[0,np.flatnonzero(np.diff(g))+1];end=np.r_[st[1:],len(g)];base=np.flatnonzero(fixed)
 assert len(base)==len(st) and np.array_equal(g[base],g[st]);rep=np.repeat(base,end-st)
 return st,end,base,rep
def action_pair(X,sourcebase):
 # Source comparator's action descriptors explicitly enter pairwise specialist.
 return np.column_stack([X,sourcebase[:,-9:],X[:,-9:]-sourcebase[:,-9:]]).astype('f4')
def hold_read(m):
 with np.load(D/f'hold_m{m:02}.npz') as z:
  a=dict(z)
 g=a['group'];st,end,base,rep=group_arrays(g,a['fixed']);x=action_pair(a['X'],a['X'][rep]);y=a['y'][:,:3];b=y[rep];dv=y-b;d=dv.min(1)
 # Correct high-dollar value damage at any declared latency plus cash deterioration.
 damage=((dv<=-25).any(1)|((b>=150)&(y<150)).any(1))
 benefit=(d>=25);zone=((b>=150)&(y<150)).any(1)
 return dict(X=x,Y=d,det=damage,benefit=benefit,zone=zone,base=base,st=st,end=end,dv=dv,a=a,rep=rep,m=m)
def sample_hold(d):
 # Keep original chosen comparator and up to seven other actions, selected
 # solely from source menu identity and deterministic RNG (not teacher labels).
 rng=np.random.default_rng(5502+d['m']);idx=[]
 for s,e,b in zip(d['st'],d['end'],d['base']):
  a=np.r_[np.arange(s,b),np.arange(b+1,e)]
  if len(a)>7:a=rng.choice(a,7,replace=False)
  idx.extend(np.r_[b,a])
 idx=np.asarray(idx,'i4')
 # Each fill contributes equal total training weight across its many contracts.
 _,inv,c=np.unique(d['a']['identity'][idx,0],return_inverse=True,return_counts=True)
 w=1/c[inv];return idx,w/w.mean()
def hold_fit(ds):
 xs=[];ys=[];p=[];r=[];ws=[]
 for d in ds:
  i,w=sample_hold(d);xs.append(d['X'][i]);ys.append(np.clip(d['Y'][i],-1500,1500));p.append(d['benefit'][i]);r.append(d['det'][i]);ws.append(w)
 X=np.concatenate(xs);Y=np.concatenate(ys);w=np.concatenate(ws)
 return dict(value=regression(X,Y,w),profit=classifier(X,np.concatenate(p),w),loss=classifier(X,np.concatenate(r),w),n=len(X))
def hold_scores(mod,d):
 return np.column_stack([pred(mod[k],d['X']) for k in ('value','profit','loss')])
def regime(X,identity):
 # Family, current age and profit mark; fixed ex-ante bins in physical coordinates.
 mark=np.sinh(X[:,172]);age=np.sinh(X[:,177])
 return (identity[:,3]==9).astype(int)*9+np.digitize(age,[7,15])*3+np.digitize(mark,[2,5])
# Select alternative using only prediction scores; no teacher labels.
def choose(st,end,base,p,kind,groupreg=None,support=None):
 out=base.copy()
 for i,(s,e,b) in enumerate(zip(st,end,base)):
  index=np.arange(s,e);a=index[index!=b];v=p[a]
  if not len(a):continue
  if kind==0:
   eligible=v[:,0]>=25;u=v[:,0]
  else:
   eligible=(v[:,0]>=25)&(v[:,1]>=.55)&(v[:,2]<=.20)&(v[:,1]>=2*v[:,2]);u=v[:,0]*(1-v[:,2])
   if kind==2 and (support is None or not support.get(int(groupreg[i]),False)):continue
  if eligible.any():out[i]=a[np.argmax(np.where(eligible,u,-1e10))]
 return out
def summary(d,sel):
 base=d['base'];change=sel!=base;dv=d['dv'][sel];v=dv.min(1);a=d['a'];y=a['y'][sel,:3];b=a['y'][base,:3]
 return dict(anchors=len(base),distinct_fills=int(len(np.unique(a['identity'][base,0]))),changes=int(change.sum()),improved=int((change&(v>0)).sum()),damaged=int((change&(v<0)).sum()),gross_robust_improvement_cents=int(v[v>0].sum()),gross_robust_damage_cents=int(-v[v<0].sum()),net_robust_cents=int(v.sum()),per_delay_delta_cents=dv.sum(0).tolist(),target_damage=int((change&((b>=150)&(y<150)).any(1)).sum()),target_rescue=int((change&((b<150)&(y>=150)).all(1)).sum()))
def calibrate(previous):
 # Previously held-out selective risk gate, never fit on current test. Group
 # overlap handled by counting distinct fills and requiring positive net.
 out={}
 for r in range(18):
  n=0;pos=neg=net=damage=0
  for d,sel,rg in previous:
   b=d['base'];u=(rg==r)&(sel!=b);v=d['Y'][sel][u];n+=len(np.unique(d['a']['identity'][sel[u],0]));pos+=sum(v>0);neg+=sum(v<0);net+=int(v.sum());damage+=int(d['zone'][sel[u]].sum())
  out[r]=bool(n>=8 and pos>=2*max(1,neg) and net>0 and damage==0)
 return out
def entry_read(m):return dict(np.load(D/f'entry_m{m:02}.npz'))
def Eside(X,s):return np.column_stack([X,np.full(len(X),s),np.full(len(X),1-2*s)]).astype('f4')
def efit(ds):
 ps=[];y=[];l=[];ax=[];ay=[];px=[];yb=[];yd=[]
 for d in ds:
  idx=np.flatnonzero(d['matched']);x=d['X'][idx];t=d['teacher'][idx];b=d['base'][idx];pp=t[:,:,0];low=t[:,:,2];row=np.arange(len(idx))
  for s in (0,1):
   xx=Eside(x,s);ps.append(xx);y.append(pp[:,s]>=150);l.append((low[:,s]<=-150)&(pp[:,s]<150))
   u=np.isfinite(d['actual'][idx,s]);ax.append(xx[u]);ay.append(d['actual'][idx,s][u]>0)
  xx=np.column_stack([x,b,1-2*b]);px.append(xx);par=pp[row,b];opp=pp[row,1-b];yb.append((opp>=150)&(opp-par>=25));yd.append(((par>=150)&(opp<150))|((par>=150)&(opp-par<=-25)))
 X=np.concatenate(ps);return dict(profit=classifier(X,np.concatenate(y)),loss=classifier(X,np.concatenate(l)),actual=classifier(np.concatenate(ax),np.concatenate(ay)),benefit=classifier(np.concatenate(px),np.concatenate(yb)),damage=classifier(np.concatenate(px),np.concatenate(yd)))
def entry_scores(mod,X,b):
 side=np.stack([np.column_stack([pred(mod[k],Eside(X,s)) for k in ('profit','loss','actual')]) for s in (0,1)],axis=1);pair=np.column_stack([X,b,1-2*b]);v=np.column_stack([pred(mod[k],pair) for k in ('benefit','damage')]);return side,v
def edecide(side,v,b):
 i=np.arange(len(b));p=side[i,b];a=side[i,1-b]
 broad=(a[:,0]-p[:,0]>=.10)
 # All three role heads contribute: max-profit opportunity, actual prior
 # confirmation, maximum-loss destructive-path risk; separate pairwise hazard.
 coop=(a[:,0]-p[:,0]>=.10)&(a[:,1]<=p[:,1]+.05)&(a[:,2]>=p[:,2]-.05)&(v[:,0]>=.55)&(v[:,1]<=.20)&(v[:,0]>=2*v[:,1])
 strict=coop&(a[:,2]>=p[:,2]+.05)&(a[:,1]<p[:,1])
 return np.stack([b,np.where(broad,1-b,b),np.where(coop,1-b,b),np.where(strict,1-b,b)],axis=1)
def esummary(d,idx,b,choice):
 pp=d['teacher'][idx,:,0];r=np.arange(len(idx));v=pp[r,choice];p=pp[r,b];u=choice!=b;relevant=(pp.max(1)>=150)&(pp[:,0]!=pp[:,1]);right=(v==pp.max(1))&relevant
 return dict(pairs=len(idx),eligible_unique=int(relevant.sum()),correct=int(right.sum()),switches=int(u.sum()),strict_rescue=int((u&(p<150)&(v>=150)).sum()),strict_damage=int((u&(p>=150)&(v<150)).sum()),gross_improvement_cents=int(np.maximum(0,v-p).sum()),gross_damage_cents=int(np.maximum(0,p-v).sum()),net_virtual_robust_cents=int((v-p).sum()),target150=int((v>=150).sum()),target300=int((v>=300).sum()),target500=int((v>=500).sum()))
def main():
 start=time.monotonic();result={};previous=[]
 for month in range(2,7):
  e=entry_read(month);em=efit([entry_read(m) for m in range(1,month)])
  idx=np.flatnonzero(e['matched']);b=e['base'][idx];side,v=entry_scores(em,e['X'][idx],b);ch=edecide(side,v,b)
  er={k:esummary(e,idx,b,ch[:,i]) for i,k in enumerate(['inherited','profit_only','reciprocal_damage','strict_actual_loss'])}
  joblib.dump(em,D/f'entry_model_m{month:02}.joblib',compress=3)
  result[month]=dict(entry=er,hold=None)
  if month>=3:
   tr=[hold_read(m) for m in range(2,month)];d=hold_read(month);mod=hold_fit(tr);p=hold_scores(mod,d);rg=regime(d['a']['X'][d['base']],d['a']['identity'][d['base']]);support=calibrate(previous)
   co=[choose(d['st'],d['end'],d['base'],p,i,rg,support) for i in range(3)]
   hr={k:summary(d,c) for k,c in zip(('profit_only','asymmetric_profit_loss','prior_regime_support'),co)}
   hr['model_rows']=mod['n'];hr['supported_regimes']=[int(k) for k,x in support.items() if x];result[month]['hold']=hr
   joblib.dump(dict(model=mod,support=support,training_months=list(range(2,month))),D/f'hold_model_m{month:02}.joblib',compress=3)
   np.savez_compressed(D/f'hold_predictions_m{month:02}.npz',base=d['base'],p=p,choose=np.stack(co),regime=rg,identity=d['a']['identity'])
   # Retain a small previous held-out evaluation table, not giant X matrices.
   previous.append((dict(base=d['base'],Y=d['Y'],zone=d['zone'],a=dict(identity=d['a']['identity'])),co[1],rg))
   del tr,d,p
  (D/'training_results.json').write_text(json.dumps(result,indent=2)+'\n')
  print('MONTH',month,json.dumps(result[month]),'elapsed',round(time.monotonic()-start,1),flush=True)
if __name__=='__main__':main()

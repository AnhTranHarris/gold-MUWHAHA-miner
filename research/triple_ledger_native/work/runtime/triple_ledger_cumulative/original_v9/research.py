"""Expanding prior-month distributional heads, causal competition and dual ledger allocation.
Requires pinned v7/v8 native cache. No current/future labels in static decision inputs.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[k]='2'
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'AOVL30_v8'))
from fit import data,R,U,P,T as V8
import numpy as np,pandas as pd
from scipy.linalg import solve
from numba import njit
import hashlib
O=Path(__file__).resolve().parent;T=Path('/tmp/aovl9');NAMES=['R32_margin','R32_cash','R33_compete','R33_capacity','R34_coop','R34_dual','R34_broad']
@njit(cache=True)
def relscore(t,sc):
 out=np.zeros(len(t),np.float32);ema=sc[0];ema2=ema
 for i in range(1,len(t)):
  k=np.exp(-min(60.,(t[i]-t[i-1])/30000.));k2=np.exp(-min(60.,(t[i]-t[i-1])/120000.));out[i]=.6*(sc[i]-ema)+.4*(sc[i]-ema2);ema=k*ema+(1-k)*sc[i];ema2=k2*ema2+(1-k2)*sc[i]
 return out
@njit(cache=True)
def route(dt,t,score,side,th,groups,y,valid,prob,typ):
 out=np.full(len(dt),-1,np.int8);slots=np.full(3,-1,np.int64);last=np.full(263,-1,np.int64);n=np.zeros((263,2));r=np.zeros((263,2));vn=np.zeros(263);vr=np.zeros(263);j=0
 for i in range(len(dt)):
  if typ==5:
   while j<i and t[j]+32000<=dt[i]:
    if out[j]>=0 and valid[j]:
     s=out[j];g=groups[j];k=np.exp(-max(0.,dt[i]-last[g])/1800000.) if last[g]>=0 else 1.;n[g]*=k;r[g]*=k;vn[g]*=k;vr[g]*=k;last[g]=dt[i];n[g,s]+=1;r[g,s]+=(y[j,s]>0)-prob[j,s];best=int(y[j,1]>y[j,0]);
     if y[j,best]>0 and y[j,0]!=y[j,1]:vn[g]+=1;vr[g]+=2*best-1-(prob[j,1]-prob[j,0])
    j+=1
  s=side[i];sc=score[i];free=0;k0=-1
  for k in range(3):
   if slots[k]<dt[i]:
    free+=1
    if k0<0:k0=k
  if free==0:continue
  if typ==3:sc-=.025*(3-free) # opportunity cost of scarce slots
  if typ==5:
   g=groups[i];k=np.exp(-max(0.,dt[i]-last[g])/1800000.) if last[g]>=0 else 1.;n[g]*=k;r[g]*=k;vn[g]*=k;vr[g]*=k;last[g]=dt[i];a0=r[g,0]/(n[g,0]+40);a1=r[g,1]/(n[g,1]+40);cor=vr[g]/(vn[g]+60);d=prob[i,1]-prob[i,0]+.4*(a1-a0)+.08*cor
   if abs(d)>.12:s=int(d>0)
   sc+=.25*(a1 if s else a0)
  if sc<th:continue
  if t[i]-dt[i]>2000:slots[k0]=dt[i]+2000
  else:out[i]=s;slots[k0]=t[i]+30000
 return out

def transform(x,new):
 # compact regularized basis: separate raw geometry, inherited head scores, and interactions with signed displacement
 z=np.tanh(np.column_stack([x[:,::2],x[:,-19:],new]).astype('f4'));return np.column_stack([np.ones(len(z),'f4'),z,z*z,z[:,-64:]*z[:,[-61]]]).astype('f4')
def predictions(a,s,z,w,mode):
 p=(z@w).reshape(-1,2,10);surv=np.minimum.accumulate(np.clip(p[:,:,:6],0,1),axis=2);cash=p[:,:,6];persist=np.clip(p[:,:,7],0,1);margin=np.clip(p[:,:,8],0,1);delay=np.clip(p[:,:,9],0,1)
 # survival curve of 0,10,20,50,100,200 cents, plus cash and path persistence
 m=.35*surv[:,:,0]+.25*surv[:,:,2]+.15*surv[:,:,4]+.10*persist+.08*margin+.07*delay
 v=.40*surv[:,:,0]+.20*surv[:,:,3]+.20*np.tanh(cash)+.10*persist+.10*delay
 op=a['p'][:,1:3];ix=np.arange(len(a));base=op[ix,s];q=m[ix,s];cashv=v[ix,s];mix=.65*base+.35*q;side=s.copy();diff=v[:,1]-v[:,0];side[abs(diff)>.075]=(diff[abs(diff)>.075]>0).astype('i1');co=.62*op[ix,side]+.23*m[ix,side]+.15*v[ix,side]
 return [(mix,s),( .72*base+.28*cashv,s),(mix+.30*relscore(a['dt'],mix),s),(mix+.20*relscore(a['dt'],mix),s),(co,side),(co,side),(.82*base+.18*q,s)],surv[:,:,0].copy()
def calc(a,score,s,th,prob,typ):return route(a['dt'].copy(),a['t'].copy(),score,s,th,a['group'][:,1].copy(),a['y'].copy(),a['valid'].copy(),prob,typ)
def threshold(a,score,s,prob,typ,n):
 lo=float(score.min())-.5;hi=float(score.max())+.5
 # calibration uses the earlier month's data only; adaptive decisions replay sequentially
 for _ in range(17):
  mid=(lo+hi)/2;c=int((calc(a,score,s,mid,prob,typ)>=0).sum());
  if c>n:lo=mid
  else:hi=mid
 return hi

def run(mode):
 rng=np.random.default_rng(901+mode);G=H=None;prev=None;records=[];cal=[];qa=[];seen=0
 for m in range(1,10):
  a,b,s,x=data(m,mode);new=np.memmap(T/f'm{m}.feat','f4','r').reshape(-1,64);paths=np.memmap(T/f'm{m}.path','i4','r').reshape(-1,2,4);d=np.fromfile(V8/f'm{m}.stress','i4').reshape(-1,3,3);z=transform(x,new);D=z.shape[1];del x,new
  if G is None:G=np.zeros((D,D));H=np.zeros((D,20))
  w=solve(G+np.eye(D)*1000,H,assume_a='pos');pred,prob=predictions(a,s,z,w,mode);np.savez_compressed(O/f'coeff_{mode}_{m}.npz',coef=w)
  arrays={};parent=b['side'].astype('i1');arrays['parent']=parent
  for name in ['R29_expert_reliable','R31_rank_parent']:
   arrays[name]=np.fromfile(V8/f'r{mode}/m{m}_{name}.bin',U)['side'].astype('i1')
  if prev is not None:pa,ps,pz,pn=prev;pp,ppr=predictions(pa,ps,pz,w,mode)
  for k,name in enumerate(NAMES):
   sc,sd=pred[k];typ=k if k in (3,5) else 0
   if prev is None:o=parent.copy();th=np.nan
   else:
    psc,psd=pp[k];th=threshold(pa,psc,psd,ppr,typ,int(pn*(1.025 if k==6 else 1.0)));o=calc(a,sc,sd,th,prob,typ)
    # prefix invariance including dual history feedback; mutate all labels after cutoff and compare full prefix
    if m in (2,5,9):
     cap=4000;aa=a[:cap].copy();aa['y'][aa['t']+32000>aa['dt'][-1]]=99999;short=calc(aa,sc[:cap],sd[:cap],th,prob[:cap],typ);assert np.array_equal(short,o[:cap]);qa.append(dict(schedule=mode,month=m,model=name,comparisons=cap))
   arrays[name]=o;cal.append(dict(schedule=mode,month=m,model=name,prior_rows=seen,threshold=th,trades=int((o>=0).sum())))
  for name,o in arrays.items():
   assert np.isin(o,[-1,0,1]).all();i=np.flatnonzero(o>=0);ss=o[i];g=a['valid'][i]>0;v=a['y'][i,ss];vv=v[g];path=paths[i,ss];ex=g&(np.sum(a['y'][i]>0,axis=1)==1);r=dict(schedule=mode,month=m,model=name,trades=len(i),strict=int(g.sum()),unknown=int((~g).sum()),wins=int((vv>0).sum()),losses=int((vv<0).sum()),breakeven=int((vv==0).sum()),gross_profit_cents=int(vv[vv>0].sum(dtype='i8')),gross_loss_cents=int(vv[vv<0].sum(dtype='i8')),net_cents=int(vv.sum(dtype='i8')),exclusive=int(ex.sum()),correct=int((ex&(v>0)).sum()),active_days=len(np.unique(a['t'][i]//86400000)),positive_ms=int(path[g,1].sum(dtype='i8')),margin_ms=int(path[g,2].sum(dtype='i8')),win_10=int((g&(v>10)).sum()),win_20=int((g&(v>20)).sum()),net_20=int((vv-20).sum(dtype='i8')),new=int((parent[i]<0).sum()),removed=int(((parent>=0)&(o<0)).sum()))
   for sd,lab in [(0,'buy'),(1,'sell')]:k=ss==sd;r[lab+'_trades']=int(k.sum());r[lab+'_wins']=int((k&g&(v>0)).sum());r[lab+'_net_cents']=int(v[k&g].sum(dtype='i8'))
   records.append(r)
  # compact decisions for exact regrading; prior rows only, no future window crossing month boundary
  out={};
  for name,v in arrays.items():out[name+'_chosen']=np.packbits(v>=0);out[name+'_sell']=np.packbits(v==1)
  np.savez_compressed(O/f'decisions_{mode}_{m}.npz',n=len(a),**out)
  mask=(a['valid']>0)&np.all(d[:,:,0]>0,axis=1)&(a['t']+32500<a['dt'][-1]);i=np.flatnonzero(mask);i=np.sort(rng.choice(i,min(len(i),18000),replace=False));Y=a['y'][i];L=paths[i];target=np.stack([*((Y>c).astype('f4') for c in [0,10,20,50,100,200]),np.arcsinh(Y/100.),L[:,:,1]/30000.,L[:,:,2]/30000.,(d[i,:,1:]>0).mean(1)],axis=2).reshape(-1,20);A=z[i].astype('f8');G+=A.T@A;H+=A.T@target;seen+=len(i);prev=(a,s,z,int((parent>=0).sum()));print(mode,m,len(a),'trained',seen,flush=True)
  pd.DataFrame(records).to_csv(O/f'monthly_{mode}.csv',index=False);pd.DataFrame(cal).to_csv(O/f'calibration_{mode}.csv',index=False);pd.DataFrame(qa).to_csv(O/f'qa_{mode}.csv',index=False)
if __name__=='__main__':run(int(sys.argv[1]))

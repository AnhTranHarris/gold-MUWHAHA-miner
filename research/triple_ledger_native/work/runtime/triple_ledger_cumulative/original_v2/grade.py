import sys, json, time, hashlib
from pathlib import Path
import numpy as np,pandas as pd
from numba import njit
from aovl30 import QT, FIELDS, oracle
work,raw,out=map(Path,sys.argv[1:]);out.mkdir(exist_ok=True)
N=228; DT=np.dtype([('id','<i8'),('t','<i8'),('decision_t','<i8'),('f','<i4'),('kind','<i4'),('complete','<i4'),('gap','<i4'),('y','<f4',(2,12)),('x','<f4',(N,))]); assert DT.itemsize==1048
rng=np.random.default_rng(41030); summaries=[];refs=[];meta=[]; qa=[]
@njit
def actual(t,b,a,f,d):
 # 28s modeled timer with an independent next-tick profit-capture arm, target in cents.
 # First quote at or after due, or next quote after observed target crossing; no retro exit.
 n=len(t); net=np.empty((len(f),2,2),np.float32); e=np.full((len(f),2,2),-1,np.int32)
 net[:]=np.nan
 for i in range(len(f)):
  k=f[i];due=t[k]+28000;timer=np.searchsorted(t,due);target=max(10,d[i])
  for s in range(2):
   if timer<n:
    e[i,s,0]=timer;net[i,s,0]=b[timer]-a[k]-2 if s==0 else b[k]-a[timer]-2
   for j in range(k+1,min(timer,n)):
    v=b[j]-a[k]-2 if s==0 else b[k]-a[j]-2
    if v>=target:
     e[i,s,1]=j+1;net[i,s,1]=b[j+1]-a[k]-2 if s==0 else b[k]-a[j+1]-2;break
   if e[i,s,1]<0:e[i,s,1]=e[i,s,0];net[i,s,1]=net[i,s,0]
 return net,e
for m in range(1,10):
 a=np.memmap(work/f'rows{m:02}.bin',DT,'r');q=np.memmap(raw/f'month{m:02}.bin',QT,'r');r=pd.read_csv(work/f'ref{m:02}.csv'); y=a['y'];b,s=y[:,0,0],y[:,1,0];valid=(a['complete']==1)&np.isfinite(b)&np.isfinite(s);strict=valid&(a['gap']<=2000);cl=np.select([~valid,(b>0)&(s<=0),(s>0)&(b<=0),(b>0)&(s>0),np.maximum(b,s)==0],['UNKNOWN','BUY_ONLY','SELL_ONLY','BOTH_PROFIT','BREAKEVEN_AVAILABLE'],default='NEITHER_PROFIT')
 # Scalar cross-check, exact deadline and all observed metrics. Independent implementation from v1, except witness convention.
 for i in rng.choice(len(a),250,replace=False):
  f=int(a['f'][i]);z,n,c,g,st,w=oracle(q['t'],q['b'],q['a'],f);assert np.allclose(z,y[i],equal_nan=True), (m,i,z,y[i]);qa.append([m,i,f])
 for k in range(3):
  for scope,mask in [('all',a['kind']==k),('strict',(a['kind']==k)&strict)]:
   for c in np.unique(cl[mask]):
    idx=mask&(cl==c);summaries.append(dict(month=m,kind=k,scope=scope,cls=c,n=int(idx.sum()),buy_peak_cents=float(np.nansum(b[idx])),sell_peak_cents=float(np.nansum(s[idx])),best_peak_cents=float(np.nansum(np.maximum(b[idx],s[idx])))))
 idx=np.flatnonzero(a['kind']==0);d=pd.DataFrame(dict(original_row=a['id'][idx],f=a['f'][idx],t=a['t'][idx],decision_t=a['decision_t'][idx],complete=valid[idx],strict=strict[idx],gap_ms=a['gap'][idx],cls=cl[idx]));d=d.merge(r,on=['original_row','f'],validate='one_to_one',sort=False);assert len(d)==len(r) and np.array_equal(d.original_row,a['id'][idx]);
 for k,side in enumerate(['buy','sell']):
  for j,fld in enumerate(FIELDS):d[side+'_'+fld]=y[idx,k,j]
 d['same_peak']=np.where(d.side=='BUY',b[idx],s[idx]);d['best_peak']=np.maximum(b[idx],s[idx]);d['direction_regret']=np.where(d.complete,d.best_peak-d.same_peak,np.nan);d['exit_regret']=np.where(d.complete&(d.hold<=30000),d.same_peak-d.net,np.nan);assert (d.exit_regret.dropna()>=0).all();d['total_regret']=d.direction_regret+d.exit_regret;d['correct_exclusive']=np.where(d.cls.isin(['BUY_ONLY','SELL_ONLY']),((d.side=='BUY')&(d.cls=='BUY_ONLY'))|((d.side=='SELL')&(d.cls=='SELL_ONLY')),np.nan);d.insert(0,'month',m);d.to_csv(out/f'AOVL30_reference_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':4});refs.append(d[['month','side','cls','complete','strict','net','hold','same_peak','best_peak','direction_regret','exit_regret','total_regret','correct_exclusive']]);
 # Replay payoffs: deterministic 28s timer and target derived only from mature past independent probes.
 # target = average positive-or-negative peak estimate (bounded positive target); 30s fallback records late.
 target=np.maximum(10,np.nan_to_num((a['x'][:,213]+a['x'][:,218])/2,nan=10)).astype('i4') # corrected below using exact memory feature locations
 # feature offsets: 192+20=212 count, 213 BUY peak, 218 SELL peak.
 net,e=actual(q['t'],q['b'],q['a'],a['f'],target);duration=np.where(e>=0,q['t'][np.maximum(e,0)]-a['t'][:,None,None],-1);np.savez(work/f'exec{m:02}.npz',net=net,e=e,duration=duration,target=target)
 meta.append(dict(month=m,rows=len(a),reference=int((a['kind']==0).sum()),clock=int((a['kind']==1).sum()),event=int((a['kind']==2).sum()),strict=int(strict.sum()),complete=int(valid.sum())))
 print('graded',m,len(a),flush=True)
r=pd.concat(refs,ignore_index=True);pd.DataFrame(summaries).to_csv(out/'population_matrix.csv',index=False);pd.DataFrame(meta).to_csv(out/'population_receipt.csv',index=False);pd.DataFrame(qa,columns=['month','row','fill']).to_csv(out/'scalar_qa.csv',index=False)
rows=[]
for scope,x in [('complete',r[r.complete]),('strict',r[r.strict])]:
 for m,g in [('ALL',x),*list(x.groupby('month'))]:
  z=g[g.cls.isin(['BUY_ONLY','SELL_ONLY'])];v=g[g.hold<=30000];rows.append(dict(scope=scope,month=m,n=len(g),buy_only=int((g.cls=='BUY_ONLY').sum()),sell_only=int((g.cls=='SELL_ONLY').sum()),both=int((g.cls=='BOTH_PROFIT').sum()),neither=int((g.cls=='NEITHER_PROFIT').sum()),breakeven=int((g.cls=='BREAKEVEN_AVAILABLE').sum()),exclusive_correct=int(z.correct_exclusive.sum()),exclusive_accuracy=z.correct_exclusive.mean(),ref_net_cents=int(g.net.sum()),same_peak_cents=g.same_peak.sum(),best_peak_cents=g.best_peak.sum(),direction_regret_cents=g.direction_regret.sum(),comparable=len(v),comparable_net_cents=int(v.net.sum()),comparable_same_peak_cents=v.same_peak.sum(),comparable_best_peak_cents=v.best_peak.sum(),exit_regret_cents=v.exit_regret.sum(),total_regret_cents=v.total_regret.sum()))
pd.DataFrame(rows).to_csv(out/'reference_summary.csv',index=False);print(pd.DataFrame(rows).query('month=="ALL"').to_string(index=False))

"""Cheap complementary screen learns offline timing targets unavailable to LN28's previous pool.
Gate comparison uses calibration days, then reports full-history diagnostics. No target is a runtime input.
"""
from research import *
from itertools import product

def fit():
 rng=np.random.default_rng(2905);xx=[];yy=[];ww=[];stats=[]
 for m in M:
  b=scores(m);f=load(m);flags,ps,a,leg,hits,old=baselines(m,b);h,j=label(b['fill'],a);ot=b['fill'][old];k=np.searchsorted(ot,a[:,2]-1000);reached=(k<len(ot))&(ot[np.minimum(k,len(ot)-1)]<=a[:,2]+1000);nov=h&~reached[j];pr=np.where(nov,.55,np.where(h,.05,.008));z=fitok(b['t'],b['fill'])&((b['mask']&3)>0)&~old&(rng.random(len(b))<pr);i=np.flatnonzero(z);counts=np.bincount(j[nov],minlength=len(a));w=np.where(nov,1/np.sqrt(np.maximum(1,counts[j])),1.);xx.append(gx(b,f,i));yy.append(nov[i]);ww.append((w[i]/pr[i]).astype('f4'));stats.append(dict(month=m,rows=len(i),positive=int(nov[i].sum()),unreachable=int((~reached).sum())));print(stats[-1],flush=True)
 x=np.concatenate(xx);y=np.concatenate(yy);w=np.concatenate(ww);mod=lgb.train(dict(PARAM,num_leaves=23,max_depth=5,seed=2905),lgb.Dataset(x,label=y,weight=w),num_boost_round=36);export(mod,'uncovered_gate');(R/'uncovered_gate_fit.json').write_text(json.dumps(dict(rows=len(y),features=x.shape[1],stats=stats,trees=36),indent=2));print('uncovered fitted',len(y),flush=True)
def score():
 model=lgb.Booster(model_file=str(R/'uncovered_gate.lgb'));import subprocess
 qa=[]
 for m in M:
  b=scores(m);f=load(m);g=np.empty(len(b),'f4');t0=time.monotonic()
  for lo in range(0,len(b),100000):
   i=np.arange(lo,min(lo+100000,len(b)));g[i]=model.predict(gx(b,f,i),num_threads=4)
  np.save(W/f'novgate{m:02}.npy',g);q=np.arange(0,len(b),max(1,len(b)//2000));x=gx(b,f,q);p=np.frombuffer(subprocess.check_output([str(W/'score'),str(x.shape[1]),str(R/'uncovered_gate.txt')],input=x.tobytes()),'f4');e=float(abs(p-g[q]).max());assert e<1e-6;qa.append(dict(month=m,rows=len(b),native_parity=len(q),max_error=e,seconds=round(time.monotonic()-t0,3)));print('scored',qa[-1],flush=True)
 (R/'uncovered_gate_qa.json').write_text(json.dumps(qa,indent=2))
def compare():
 rows=[];aa=[]
 for m in M:
  b=scores(m);flags,ps,a,leg,hits,old=baselines(m,b);z=calok(b['t'],b['fill']);valid=(b['mask']&3)>0;ref=a[calblock(a[:,2])&(a[:,2]%DAY<DAY-10000),2];a1=np.load(W/f'gate{m:02}.npy',mmap_mode='r');a2=np.load(W/f'novgate{m:02}.npy',mmap_mode='r');raw=b['p'][:,:4].max(1);aa.append((b,old,valid,z,ref,a1,a2,raw))
 budget=sum(int(((g>=json.loads((R/'gate_selected.json').read_text())['threshold'])&~old&valid&z).sum()) for b,old,valid,z,ref,g,n,raw in aa)
 # Conditional complementarity: blend scores with a novelty head, with equal total deep compute budget.
 # Normalize via fixed pooled calibration quantiles rather than per-month/phase quotas.
 vals=[]
 for j in (5,6,7):
  v=np.concatenate([a[j][a[2]&a[3]&~a[1]][::5] for a in aa]);vals.append((float(np.quantile(v,.5)),float(np.quantile(v,.95))))
 for w1,w2,w3 in [(1,0,0),(0,0,1),(0,1,0),(.25,.5,.25),(.0,.5,.5),(.1,.3,.6),(.1,.6,.3),(.4,.2,.4),(.2,.2,.6),(.1,.8,.1)]:
  weights=[w1,w2,w3];ss=[]
  for b,old,valid,z,ref,g,n,raw in aa:
   vv=np.zeros(len(b),'f4')
   for w,v,(med,hi) in zip(weights,(g,n,raw),vals):vv+=w*(v-med)/max(hi-med,1e-7)
   ss.append(vv)
  qq=np.concatenate([v[a[2]&a[3]&~a[1]] for a,v in zip(aa,ss)]);th=float(np.quantile(qq,1-budget/len(qq)));co=cnt=ledger=0
  for a,v in zip(aa,ss):
   b,old,valid,z,ref,*_=a;k=(old|((v>=th)&valid))&z;cnt+=int(k.sum());co+=int(timing(b['fill'][k],ref));ledger+=len(ref)
  rows.append(dict(w1=w1,w2=w2,w3=w3,threshold=th,candidates=cnt,timing=co,ledger=ledger));print('cal screen',rows[-1],flush=True)
 d=pd.DataFrame(rows);d.to_csv(R/'uncovered_gate_calibration.csv',index=False);best=d.sort_values(['timing','candidates'],ascending=[False,True]).iloc[0];cfg=dict(weights=[float(best[k]) for k in ['w1','w2','w3']],threshold=float(best.threshold),scales=vals);(R/'uncovered_gate_selected.json').write_text(json.dumps(cfg,indent=2));res=[]
 for m,a in zip(M,aa):
  b,old,valid,z,ref,g,n,raw=a;v=np.zeros(len(b),'f4')
  for w,p,(med,hi) in zip(cfg['weights'],(g,n,raw),vals):v+=w*(p-med)/max(hi-med,1e-7)
  keep=old|((v>=cfg['threshold'])&valid);a0,_=target(m);co=int(timing(b['fill'][keep],a0[:,2]));res.append(dict(month=m,candidates=int(keep.sum()),timing=co,ledger=len(a0)));np.save(W/f'novkeep{m:02}.npy',np.flatnonzero(keep));print('full screen',res[-1],flush=True)
 pd.DataFrame(res).to_csv(R/'uncovered_gate_full.csv',index=False)
if __name__=='__main__':
 if sys.argv[1]=='fit':fit()
 elif sys.argv[1]=='score':score()
 else:compare()

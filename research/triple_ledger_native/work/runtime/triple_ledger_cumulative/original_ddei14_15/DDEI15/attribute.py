import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',DDEI_RAW=os.getenv('DDEI_RAW','/tmp/ddei07raw'))
import pathlib,importlib.util,sys
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;sp=importlib.util.spec_from_file_location('d14',D.parent/'DDEI14'/'run.py');J=importlib.util.module_from_spec(sp);sp.loader.exec_module(J);A=J.A;R=J.R
out=[];day=[]
for m in range(1,10):
 q=R.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')];changes=J.read(D/f'changes_{m}.npz');f,s,r,_=A.source_or_frozen(m,R.CF[0],q,gap);key='R99 broad_ledger_0_profit';ix=changes[key+'_ix'];rr=changes[key+'_r'];a,b=R.grade(q,gap,f[ix],s[ix],r[ix],0);v,k=R.grade(q,gap,f[ix],s[ix],rr,0);d=np.zeros(len(f),'i4');d[ix]=np.where(b&k,v-a,0);ii=J.indices(m,0,len(f),False) if m>1 else np.array([],int);ww=J.indices(m,0,len(f),True) if m>1 else np.array([],int);other=np.ones(len(f),bool);other[ii]=other[ww]=False
 for name,mask in [('full',np.ones(len(f),bool)),('initial',np.isin(np.arange(len(f)),ii)),('wide',np.isin(np.arange(len(f)),ww)),('outside_both',other)]:
  n=mask.sum();v=d[mask];out.append(dict(month=m,kind=name,n=n,delta_cents=v.sum(),mean_cents=v.mean() if n else np.nan,sd_cents=v.std(ddof=1) if n>1 else np.nan,gains=int(v[v>0].sum()),losses=int(v[v<0].sum()),changed_nonzero=int((v!=0).sum())))
 for t in np.unique(q['t'][f]//86400000):
  u=q['t'][f]//86400000==t;day.append(dict(month=m,utc_day=int(t),n=int(u.sum()),delta_cents=int(d[u].sum()),gains=int(d[u&(d>0)].sum()),losses=int(d[u&(d<0)].sum())))
 print(m,len(f),d.sum(),flush=True)
a=pd.DataFrame(out);a.to_csv(D/'sample_attribution.csv',index=False);pd.DataFrame(day).to_csv(D/'daily_attribution.csv',index=False)

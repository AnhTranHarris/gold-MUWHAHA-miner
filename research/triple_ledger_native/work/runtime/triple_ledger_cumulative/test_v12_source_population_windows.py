import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import json
from pathlib import Path
import numpy as np,pandas as pd
from v12_source_population_windows import ArchivePopulation
W=Path(__file__).resolve().parent;T=W.parent/'tl_v12_complete_work';S=W.parent/'tl_r66_scratch';Q=W.parent/'tl_range05_scratch/raw'
a=ArchivePopulation(S,Q,T,W.parent/'AOVL30_v11_trajectory_opportunity_research.zip')
rec=[];sample={};train=pd.read_csv(W/'original_v12/training.csv');path=pd.read_csv(W/'original_v12/path_training_partial.csv');checks=0
for m in range(1,10):
 r=a.load_month(m);print('source month',m,'opportunities',len(r.f),'samples',{k:len(v) for k,v in r.selected.items()},flush=True)
 for k,v in r.selected.items():sample[f'{m}_{k}']=v;sample[f'{m}_{k}_fill']=r.f[v]
 if m>=2:
  h=a.windows(m,int(r.dt.min()));n=sum(len(z.selected['probe']) for z in h);npth=sum(len(z.selected['path']) for z in h);ex=sum(int(((z.y[z.selected['path']]>0).sum(1)==1).sum()) for z in h)
  for mode in (0,1):
   y=np.concatenate([z.y[z.selected['book'+str(mode)]] for z in h]);s=np.concatenate([z.parents[mode][z.selected['book'+str(mode)]] for z in h]);perfect=int(((y.max(1)>0)&(y[:,0]!=y[:,1])).sum())
   for side in (0,1):
    t=train[(train.month==m)&(train.schedule==mode)&(train.side==side)].iloc[0];assert (n,int((s==side).sum()),perfect)==(t.probe_rows,t.actual_rows,t.perfect_rows),(m,mode,side,n,int((s==side).sum()),perfect,tuple(t));checks+=3
  for side in (0,1):
   p=path[(path.month==m)&(path.side==side)]
   if len(p):assert (npth,ex)==(p.iloc[0].path_rows,p.iloc[0].exclusive_rows),(m,npth,ex,p);checks+=2
  for mode in (0,1):
   for side in (0,1):
    jobs=a.original_fit_inputs(m,int(r.dt.min()),mode,side)
    for name,j in jobs.items():
     X,Y=j.arguments['z'],j.arguments['Y'];assert X.shape==(len(Y),161) and np.isfinite(X).all() and np.isfinite(Y).all()
    rec.append(dict(month=m,schedule=mode,side=side,jobs={k:len(v.arguments['z']) for k,v in jobs.items()}));del jobs
  print('original sample count and fit-argument parity',m,checks,flush=True)
np.savez_compressed(W/'v12_original_sample_identities.npz',**sample)
(W/'v12_original_source_windows_receipt.json').write_text(json.dumps(dict(status='PASS_ORIGINAL_SOURCE_REFERENCE_POPULATION_WINDOWS',source_rows=sum(len(r.f) for r in a.months.values()),archived_count_checks=checks,fit_argument_bindings=sum(len(x['jobs']) for x in rec),jobs=rec,source_hashes=a.provenance,fit_called=False,domain='Original reference source population; archived selected reference is not Actual settlement; no new book training or authority.'),indent=2)+'\n')
print('PASS',checks,len(rec),flush=True)

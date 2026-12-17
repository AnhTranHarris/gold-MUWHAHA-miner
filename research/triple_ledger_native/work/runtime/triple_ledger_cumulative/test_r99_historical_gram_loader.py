"""Independent read-only loader qualification. No residual execution or fitting."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np,json
from pathlib import Path
from r99_gram_connection import HistoricalGram
W=Path(__file__).resolve().parent;bank=HistoricalGram(W);loaded=0;early=0;immutable=0;absent=0
for mode in (0,1):
 for month in range(2,10):
  t=int(np.datetime64(f'2026-{month:02d}-01','ms').astype('i8'))
  for role in ('actual','virtual','direct'):
   for side in (0,1):
    p=bank.prior(mode,month,role,side,t);loaded+=1
    for arr in (p.inverse,p.weights):
     try:arr.setflags(write=True);raise AssertionError('mutable prior')
     except ValueError:immutable+=1
    for cutoff in (p.training_end_ms,t-1):
     try:bank.prior(mode,month,role,side,cutoff);raise AssertionError('premature prior')
     except ValueError:early+=1
  for role in ('loss','invalid'):
   try:bank.prior(mode,month,role,0,t);raise AssertionError('invented role')
   except ValueError:absent+=1
 t=int(np.datetime64('2026-01-01','ms').astype('i8'))
 try:bank.prior(mode,1,'actual',0,t);raise AssertionError('invented January prior')
 except ValueError:absent+=1
assert loaded==96
r=dict(status='PASS_READ_ONLY_HISTORICAL_PRIOR_LOADER',loaded=loaded,early_rejections=early,immutability_rejections=immutable,missing_prior_rejections=absent,fit_called=False,residual_executed=False)
(W/'r99_gram_loader_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(r)

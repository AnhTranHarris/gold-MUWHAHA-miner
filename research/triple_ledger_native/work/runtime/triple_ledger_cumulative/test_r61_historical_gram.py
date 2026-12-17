import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import json
import numpy as np
from r61_historical_gram import R61HistoricalGram,ROOT
bank=R61HistoricalGram();n=early=immutable=0
for mode in (0,1):
 for m in range(2,10):
  now=int(np.datetime64(f'2026-{m:02d}-01','ms').astype('i8'))
  for role in ('actual','virtual'):
   for s in (0,1):
    p=bank.prior(mode,m,role,s,now);n+=1
    try:bank.prior(mode,m,role,s,p.training_end_ms)
    except ValueError:early+=1
    else:raise AssertionError('premature prior accepted')
    for a in (p.weights,p.inverse):
     try:a.setflags(write=True)
     except ValueError:immutable+=1
     else:raise AssertionError('prior mutable')
try:bank.historical_mode5(int(np.datetime64('2026-03-01','ms').astype('i8')))
except ValueError:early+=1
else:raise AssertionError('future July history accepted in March')
args=bank.historical_mode5(int(np.datetime64('2026-09-01','ms').astype('i8')));assert len(args.arguments['base'])==23296
assert n==64 and immutable==128 and early==65
r=dict(status='PASS_R61_ORIGINAL_PRIOR_LOADER',prior_banks=n,premature_rejections=early,immutable_checks=immutable,mode5_prior_rows=len(args.arguments['base']),fit_executed=False,calibration_executed=False,residual_executed=False)
(ROOT/'r61_prior_loader_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(r)

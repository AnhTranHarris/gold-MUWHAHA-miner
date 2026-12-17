"""Exact historical 4B source probability rows: no fitting, unknown class retained."""
import json,os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import numpy as np,pandas as pd
from h06r4b_source import D,W,get,B,immutable_npz
from h06r4b_probability_runtime import row
month=3
q,gap,f,s,r,d=get(month);x,o,g,im,ty,ca,rr,mk=d
out=[]
for mode,co in immutable_npz(D/f'models_{month}.npz').items():
    pred=B['predict'](d,co,mode)
    for act in (range(3) if mode=='cost' else range(3,6)):
        mask=(o>0)&(x[:,:,1]*30000+[1000,3000,5000][act%3]<=29000)
        out.append(row(month,mode,act,pred[1][:,:,act][mask],ty[:,:,act][mask]))
actual=pd.DataFrame(out);expected=pd.read_csv(D/f'prob_{month}.csv');pd.testing.assert_frame_equal(actual,expected,check_dtype=False,check_exact=True)
receipt=dict(status='PASS_ORIGINAL_4B_PROBABILITY_SOURCE',month=month,rows=len(actual),observations=int(actual.n.sum()),unknown_labels=int(actual.unknown.sum()),fit_called=False)
assert receipt['unknown_labels']>0
(W/'h06r4b_probability_source_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt,flush=True)

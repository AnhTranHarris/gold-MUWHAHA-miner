"""Exercise original reference source extraction and exact frozen prior-fold bindings; no fit."""
import json
import numpy as np
from h06r4hi_connection import W,A,B,HD,ID,OriginalPopulation,bank,G,J,freeze,signature
q=np.memmap(W.parent/'tl_range05_scratch/raw/month02.bin',freeze.Q,'r');p=OriginalPopulation(q,2)
r={}
# The source teacher is the original positive-source cohort, separate from native Actual cash.
s=p.get('4H','source');r['teacher_rows']=len(s['s']);r['teacher_side_counts']=np.bincount(s['s'],minlength=2).tolist()
for fam,modes,ns,d in [('4H',G,A,HD),('4I',J,B,ID)]:
 z=p.get(fam,'R99 broad');bank0,gates=bank(d,2,modes);tc=bank0['teacher'];day=np.unique(z['t']//86400000);early=int(day[int(.30*len(day))]*86400000);split=int(day[int(.65*len(day))]*86400000);mask=(z['t']>=early)&(z['t']+32000<split)
 requests={}
 for m in modes:
  decision=ns['choice' if fam=='4H' else 'decision'];xx=ns['features'](z,m,tc);assert np.isfinite(xx).all();rr=decision(z,m,tc,bank0[m],0)[0]
  with np.load(d/'decisions_2.npz',allow_pickle=False) as v:
   np.testing.assert_array_equal(rr,v['R99 broad_'+m+'_shadow'])
  signature(ns['fit']).bind(z,m,tc,mask);requests[m]=len(rr)
 r[fam]=dict(sample=len(z['f']),known=int(z['known'].sum()),prior_fold_rows=int(mask.sum()),modes=requests,early_ms=early,split_ms=split,fit_called=False)
 if fam=='4H':hi=z['idx'].copy()
 else:assert len(np.intersect1d(hi,z['idx']))==0;r['disjoint_samples']=True
(W/'h06r4hi_original_source_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r),flush=True)

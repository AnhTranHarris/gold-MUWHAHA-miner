from types import SimpleNamespace
import numpy as np,json
from ln26_29_connection import W,LN2629Receiver
from ln29_expert_learning_connection import LN29ExpertReceiver,NAMES,ALL_NAMES
p=W.parent/'ln31_source_recovery/month05.bin';q=np.memmap(p,dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')[:35116]
parent=LN2629Receiver(SimpleNamespace(q=q,month=5,lane_map=[],records=[]));parent.connect();r=LN29ExpertReceiver(parent)
a=next((W.parent/'TL_V16_MASK_REPAIR_WORK/archives').glob('R9_FEB_SEP_COINEXX*zip'))
cut=int(q['t'][0])+32*86400000
jobs=r.prepare_source_fold(a,5,cutoff_ms=cut,rng_gate=np.random.default_rng(2901),rng_deep=np.random.default_rng(2902),rng_experts=np.random.default_rng(2904),rng_novelty=np.random.default_rng(2905))
assert set(jobs)=={'gate','correct','novel','subsequent','uncovered_gate',*((n,s) for n in NAMES for s in (1,-1))}
assert all(len(v['X'])==len(v['y'])==len(v['weight']) and not v['fit_allowed'] and v['reference_only'] for v in jobs.values())
assert np.any(jobs['subsequent']['y']==1) and np.any(jobs['subsequent']['y']==0)
r=dict(quote_rows=len(q),source_archive_sha256=jobs['gate']['source_archive_sha256'],heads={str(k):dict(rows=len(v['y']),positive=int((v['y']==1).sum()),negative=int((v['y']==0).sum()),features=v['X'].shape[1]) for k,v in jobs.items()},fit_called=False,complete_candidate_fold=False,reference_only=True)
(W/'ln29_source_fold_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))

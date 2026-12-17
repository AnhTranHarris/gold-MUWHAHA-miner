import argparse,json,numpy as np
from pathlib import Path
from ln26_29_connection import LN2629Receiver,W
from ln27_28_competing_learning import LN2728LearningReceiver,source_reference,HEAD27,HEAD28
from h06r_cycles123_connection import Cycle123Receiver
from ln26_authority_learning import LN26AuthorityLearningReceiver,HEADS
p=argparse.ArgumentParser();p.add_argument('tape');p.add_argument('archive');p.add_argument('--witness',default=str(W/'h06r4klm_native_witness'));a=p.parse_args()
q=np.memmap(a.tape,dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')[:30000]
f=Cycle123Receiver.from_saved(q,Path(a.witness));r=LN2629Receiver(f);r.connect();rc=LN2728LearningReceiver(r);res=rc.connect();assert res['recipient_origins']==54 and res['recipient_lanes']==30
for k in rc.routes:
 for n in HEAD27+HEAD28:
  v=rc.read(k,n,int(q['t'][-1])+1);assert np.all(v['maturity_ms']<=q['t'][-1]) and np.all(v['y']>=0) and not v['fit_ready']
ref,leg,h=source_reference(a.archive,2)
l26=LN26AuthorityLearningReceiver(r);v26=l26.connect();assert v26['heads']==39 and v26['recipient_lanes']==30
for k in l26.routes:
 for n in HEADS:
  v=l26.read(k,n,int(q['t'][-1])+1);assert np.all(v['maturity_ms']<=q['t'][-1]) and not v['fit_ready']
f26=l26.original_sampling(ref,leg,2,complete_population=False,frontier=int(q['t'][-1]),diagnostic=True);assert len(f26)==39 and all(not v['fit_ready'] and np.isfinite(v['weight']).all() for v in f26.values())
v26['source_diagnostic']={str(k):dict(width=v['X'].shape[1],rows=len(v['y']),positive=int((v['y']>0).sum()),negative=int((v['y']==0).sum()),rounds=v['num_boost_round']) for k,v in f26.items()};res['LN26']=v26
fold=rc.original_sampling(ref,leg,2,*[np.random.default_rng(n) for n in (2701,2703,2801,2804)],complete_population=False,frontier=int(q['t'][-1]),diagnostic=True)
assert len(fold)==20 and all(not v['fit_ready'] and len(v['X'])==len(v['y'])==len(v['weight']) and np.isfinite(v['weight']).all() for v in fold.values())
res.update(reference_archive_sha256=h,original_reference_rows=len(ref),native_quotes=len(q),original_reference_diagnostic={str(k):{'width':int(v['X'].shape[1]),'sample_rows':len(v['X']),'positives':int((v['y']>0).sum()),'negatives':int((v['y']==0).sum()),'rounds':v['num_boost_round']} for k,v in fold.items()},complete_source_candidate_population=False,full_chronology_executed=False)
(W/'ln27_28_competing_learning_receipt.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2),flush=True)

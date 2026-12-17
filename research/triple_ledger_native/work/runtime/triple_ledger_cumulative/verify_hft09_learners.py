"""Focused HFT09 recipient integration on retained original February native evidence."""
import argparse,json
from hft09_learner_connection import *
p=argparse.ArgumentParser();p.add_argument('--raw',required=True);a=p.parse_args();q=np.memmap(a.raw,dtype=freeze.Q,mode='r');c=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness');h=HFTReceiver(c);eight=HFT8Receiver(h);parent=HFT8ParentMemoryReceiver(eight);r=HFT9Receiver(parent);d=r.connect();assert d['origins']==54 and d['recipient_lanes']==30 and not d['fit_called'];n=Counter();bybook={}
for key,lane in r.lanes.items():
    assert not r.fit_arguments(key,int(q['t'][0]));calls=r.fit_arguments(key,int(q['t'][-1])+1);n.update(calls.keys());bybook.setdefault(lane['teacher'][0],Counter()).update(calls.keys())
d['deferred_bindings']=sum(n.values());d['binding_names']=dict(n);d['bindings_by_book']={str(k):dict(v) for k,v in bybook.items()};(W/'hft09_learner_receipt.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(d,indent=2))

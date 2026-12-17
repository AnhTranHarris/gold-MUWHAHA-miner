import argparse,json
from hft01_07_learner_connection import *
p=argparse.ArgumentParser();p.add_argument('--raw',required=True);a=p.parse_args();q=np.memmap(a.raw,dtype=freeze.Q,mode='r');c=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness');h=HFTReceiver(c);result={}
for name,r in [('HFT01',HFT1Receiver(h)),('HFT07',HFT7LearnerReceiver(h))]:
 d=r.connect();assert d['origins']==54 and d['recipient_lanes']==30 and not d['fit_called'];n=Counter()
 for key in r.lanes:
  assert not r.fit_arguments(key,int(q['t'][0]));n.update(r.fit_arguments(key,int(q['t'][-1])+1).keys())
 d['deferred_bindings']=sum(n.values());d['binding_names']=dict(n);result[name]=d;print(name,d,flush=True)
(W/'hft01_07_learner_receipt.json').write_text(json.dumps(result,indent=2)+'\n')

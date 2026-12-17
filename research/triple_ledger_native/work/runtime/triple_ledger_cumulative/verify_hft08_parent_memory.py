import argparse,json
from hft08_parent_memory_connection import *
p=argparse.ArgumentParser();p.add_argument('--raw',required=True);a=p.parse_args();q=np.memmap(a.raw,dtype=freeze.Q,mode='r');c=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness');h=HFTReceiver(c);r=HFT8Receiver(h);z=HFT8ParentMemoryReceiver(r);d=z.connect();print(d,flush=True);assert d['origins']==54 and d['recipient_lanes']==30 and not d['fit_called'];n=Counter()
for key in z.lanes:
 assert not z.fit_arguments(key,int(q['t'][0]));n.update(z.fit_arguments(key,int(q['t'][-1])+1).keys())
d['deferred_bindings']=sum(n.values());d['binding_names']=dict(n);(W/'hft08_parent_memory_receipt.json').write_text(json.dumps(d,indent=2)+'\n');print(d,flush=True)

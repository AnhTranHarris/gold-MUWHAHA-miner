"""Focused existing native recipient witness; never fits or reruns ordinary execution."""
import argparse,json
from hft08_connection import *
p=argparse.ArgumentParser();p.add_argument('--raw',required=True);p.add_argument('--witness',default=str(W/'h06r4klm_native_witness'));a=p.parse_args()
q=np.memmap(a.raw,dtype=freeze.Q,mode='r');c=Cycle123Receiver.from_saved(q,a.witness);r=HFTReceiver(c);rr=HFT45Receiver(r);r6=HFT6Receiver(r);r8=HFT8Receiver(r);receipt={};front=int(q['t'][-1])+1
for n in (2,3,4,5,6,8):
    if n in (2,3,4,5):
        x=r if n<=3 else rr;d=x.connect(n);lanes=x.lanes[n];args=lambda k,f:x.fit_arguments(n,k,f)
    else:
        x=r6 if n==6 else r8;d=x.connect();lanes=x.lanes;args=x.fit_arguments
    assert d['recipient_origins']==54 and d['recipient_lanes']==30 and d['nonempty']==54 and not d['fit_called'] and not d['authority_changed']
    bindings=Counter()
    for k in lanes:
        assert not args(k,int(q['t'][0]));bindings.update(args(k,front).keys())
    d['deferred_bindings']=sum(bindings.values());d['binding_names']=dict(bindings);receipt[f'HFT{n:02d}']=d;print(n,d,flush=True)
    # Release already demonstrated lane aggregates before the next family.
    lanes.clear()
(W/'hft02_08_connection_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')

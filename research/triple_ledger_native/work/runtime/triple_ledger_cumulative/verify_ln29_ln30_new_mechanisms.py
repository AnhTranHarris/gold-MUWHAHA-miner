import argparse,json,numpy as np
from pathlib import Path
from ln26_29_connection import LN2629Receiver,W
from ln30_original_admission import LN30AdmissionReceiver
from ln29_expert_learning_connection import LN29ExpertReceiver
from h06r_cycles123_connection import Cycle123Receiver
p=argparse.ArgumentParser();p.add_argument('tape');p.add_argument('--witness',default=str(W/'h06r4klm_native_witness'));a=p.parse_args()
q=np.memmap(a.tape,dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')[:30000]
f=Cycle123Receiver.from_saved(q,Path(a.witness));r=LN2629Receiver(f);r.connect()
x=LN30AdmissionReceiver(r);v=x.connect();y=LN29ExpertReceiver(r);z=y.connect()
assert v['recipient_origins']==z['recipient_origins']==54 and v['recipient_lanes']==z['recipient_lanes']==30
assert set(v['branches'])=={'free','a','b','c','d'} and all(d['proposals']>0 and d['recipient_deliveries']>0 for d in v['branches'].values())
assert all(d['observed']>0 for bk in z['book_observations'].values() for d in bk.values())
for key in y.routes:
 for name in ('parent_expert','expanded_expert','alternative_expert','uncovered_gate'):
  packet=y.read(key,name,int(q['t'][-1])+1);assert np.all(packet['maturity_ms']<=q['t'][-1]) and not packet['fit_ready']
receipt={'ln29':z,'ln30':v,'fit_called':False,'authority_changed':False,'full_native_chronology_executed':False,'native_tape_quotes':len(q),'new_mechanism_witness_only':True}
(W/'ln29_ln30_new_mechanisms_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))

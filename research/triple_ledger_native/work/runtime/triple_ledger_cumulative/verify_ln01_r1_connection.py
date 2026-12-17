import json,numpy as np
from ln01_r1_connection import LN01R1Receiver,W,S
from h06r_cycles123_connection import Cycle123Receiver
q=np.memmap('/mnt/data/tl_range05_scratch/raw/month02.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')[:30000]
f=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness');r=LN01R1Receiver(f);a=r.connect();assert a['nonempty_origins']==54 and a['recipient_lanes']==30 and a['paths']==1443
for k,l in r.lanes.items():
 for p in l['paths']:assert all(z['identity']!=p['identity'] for z in r.read(k,p['ready_ms']))
(W/'ln01_r1_native_receipt.json').write_text(json.dumps(a,indent=2)+'\n');print(json.dumps(a,indent=2))

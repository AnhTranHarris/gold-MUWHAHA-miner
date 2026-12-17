import json,numpy as np
from ln26_29_connection import LN2629Receiver,W
from h06r_cycles123_connection import Cycle123Receiver
q=np.memmap('/mnt/data/tl_range05_scratch/raw/month02.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')[:30000]
front=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness');r=LN2629Receiver(front);receipt=r.connect();assert receipt['nonempty_origins']==54 and receipt['recipient_lanes']==30
for key,lane in r.lanes.items():
 for p in lane['paths']:assert all(x['identity']!=p['identity'] for x in r.mature_paths(key,p['ready_ms']))
(W/'ln26_29_native_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))

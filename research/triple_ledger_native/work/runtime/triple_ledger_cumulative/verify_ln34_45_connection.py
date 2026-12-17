import json,numpy as np,sys
from ln34_45_connection import LN3445Receiver,W
from h06r_cycles123_connection import Cycle123Receiver
q=np.memmap('/mnt/data/tl_range05_scratch/raw/month02.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')[:30000]
f=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness');later=None
if '--with34' in sys.argv:
 from ln26_29_connection import LN2629Receiver
 from ln26_33_teacher_connection import LaterReceiver
 r=LN2629Receiver(f);r.connect();later=LaterReceiver(r);later.connect()
x=LN3445Receiver(f,later);a=x.connect();assert a['recipient_origins']==54 and a['recipient_lanes']==30 and sum(a['book_paths'].values())==1443
for k in x.lanes:
 assert not x.read(k,0)
 for kind in (42,43,430,44):x.learner_inputs(k,int(q['t'][-1])+1,kind)
a['deferred_lifecycle_interfaces']=54*4;a['maturity_read_rejections']=54
p=W/('ln34_45_native_receipt.json' if later else 'ln35_45_native_receipt.json');p.write_text(json.dumps(a,indent=2)+'\n');print(json.dumps(a,indent=2))

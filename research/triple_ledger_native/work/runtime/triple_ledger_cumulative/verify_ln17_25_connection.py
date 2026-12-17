import hashlib,json,numpy as np
from ln17_25_connection import LN1725Receiver,W
from h06r_cycles123_connection import Cycle123Receiver
q=np.memmap('/mnt/data/tl_range05_scratch/raw/month02.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')[:30000]
front=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness');r=LN1725Receiver(front);receipt=r.connect();early=0;known=0
for key,lane in r.lanes.items():
 for path in lane['paths']:
  assert all(z['identity']!=path['identity'] for z in r.mature_paths(key,path['ready_ms']));early+=1
 for name in ('sync','kernel','aux','micro','trajectory','innovation'):
  a=r.mature_teacher(key,name,int(q['t'][-1])+1);known+=len(a['rows']);assert len(r.mature_teacher(key,name,int(q['t'][0]))['rows'])==0
receipt.update(maturity_boundary_rejections=early,mature_teacher_deliveries=known)
print(json.dumps(receipt,indent=2));assert receipt['nonempty_origins']==54 and receipt['recipient_lanes']==30; (W/'ln17_25_native_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')

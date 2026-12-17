import json,numpy as np
from ln26_29_connection import LN2629Receiver,W
from ln26_33_teacher_connection import TeacherReceiver,LaterReceiver
from h06r_cycles123_connection import Cycle123Receiver
q=np.memmap('/mnt/data/tl_range05_scratch/raw/month02.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')[:30000]
f=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness');r=LN2629Receiver(f);a=r.connect();assert a['nonempty_origins']==54
teacher=TeacherReceiver(f,r.teacher_streams,r.lanes);a['teacher']=teacher.connect();print('teacher',a['teacher'],flush=True);(W/'ln26_29_native_teacher_receipt.json').write_text(json.dumps(a,indent=2)+'\n')
rr=LaterReceiver(r);b=rr.connect();assert b['recipient_origins']==54
(W/'ln30_33_reference_receipt.json').write_text(json.dumps(b,indent=2)+'\n');print(json.dumps(b,indent=2))

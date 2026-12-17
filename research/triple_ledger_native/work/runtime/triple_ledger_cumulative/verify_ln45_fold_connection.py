import json,numpy as np
from ln43_44_teacher_connection import LN4344TeacherReceiver,W,Q
from ln45_fold_connection import LN45FoldReceiver
from h06r_cycles123_connection import Cycle123Receiver
q=np.memmap('/mnt/data/tl_range05_scratch/raw/month02.bin',Q,'r')[:30000];f=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness');p=LN4344TeacherReceiver(f);p.connect();r=LN45FoldReceiver(p);a=r.connect();assert a['recipient_origins']==54 and a['recipient_lanes']==30 and a['deferred_fold_bindings']==54*24
for m,z in r.archive.months.items():assert not len(r.archive.read(m,int(z['decision_ms'].min()))['scores']);assert len(r.archive.read(m,int(z['decision_ms'].max())+1)['scores'])==len(z['scores'])
(W/'ln45_fold_connection_receipt.json').write_text(json.dumps(a,indent=2)+'\n');print(json.dumps(a,indent=2))

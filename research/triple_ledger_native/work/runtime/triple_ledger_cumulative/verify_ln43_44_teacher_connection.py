import json,numpy as np
from ln43_44_teacher_connection import LN4344TeacherReceiver,source_sample,W,Q
from h06r_cycles123_connection import Cycle123Receiver
path='/mnt/data/tl_range05_scratch/raw/month02.bin';q=np.memmap(path,Q,'r')[:30000];f=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness');r=LN4344TeacherReceiver(f);a=r.connect();assert a['recipient_origins']==54 and a['recipient_lanes']==30;print('native',json.dumps(a),flush=True);s=source_sample(path);print('source',json.dumps(s),flush=True);(W/'ln43_44_teacher_receipt.json').write_text(json.dumps(dict(native=a,source=s),indent=2)+'\n')

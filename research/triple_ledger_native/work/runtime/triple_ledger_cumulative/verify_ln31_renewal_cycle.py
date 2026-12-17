import json,sys
from pathlib import Path
import numpy as np
from ln26_29_connection import LN2629Receiver,W
from h06r_cycles123_connection import Cycle123Receiver
from ln31_renewal_cycle_connection import LN31RenewalCycleReceiver
q=np.memmap(sys.argv[1],dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')[:30000]
f=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness');p=LN2629Receiver(f);p.connect();r=LN31RenewalCycleReceiver(p);out=r.connect();assert len(r.policies)==25 and out['recipient_origins']==54 and out['recipient_lanes']==30
assert all(v['proposals']>0 for v in out['variants'].values())
counts={}
for key in r.routes:
 a=r.read(key,int(q['t'][-1])+1);assert np.all(a['pairs'][:,5]<=q['t'][-1]);assert (a['same_count']<=a['event_count']).all();assert (a['cycle_same']<=a['cycle_count']).all();assert a['paths'];counts[str(key)]={'pairs':len(a['pairs']),'paths':len(a['paths'])}
out.update(native_quotes=len(q),read_receipt=counts,full_chronology_executed=False);(W/'ln31_renewal_cycle_receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({k:v for k,v in out.items() if k!='read_receipt'},indent=2))

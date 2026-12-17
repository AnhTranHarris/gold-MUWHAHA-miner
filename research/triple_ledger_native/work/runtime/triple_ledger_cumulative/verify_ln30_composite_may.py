from types import SimpleNamespace
import numpy as np,json
from ln26_29_connection import W,LN2629Receiver
from ln30_original_admission import LN30AdmissionReceiver
from ln30_composite_connection import LN30CompositeReceiver
p=W.parent/'ln31_source_recovery/month05.bin';q=np.memmap(p,dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')[:35116]
parent=LN2629Receiver(SimpleNamespace(q=q,month=5,lane_map=[],records=[]));parent.connect()
a=LN30AdmissionReceiver(parent);a.connect();r=LN30CompositeReceiver(parent,a);x=r.connect();assert set(x['policies'])=={'sequence','mil','economic','calibration','trajectory','shadow'} and all(n>0 for n in x['policies'].values());assert x['legacy_in_prefix']>0
x['reference_only']=True;x['quote_rows']=len(q);(W/'ln30_composite_may_receipt.json').write_text(json.dumps(x,indent=2)+'\n');print(json.dumps(x,indent=2))

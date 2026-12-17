import json
import numpy as np
from ln26_29_connection import W,LN2629Receiver
from ln32_complete_connection import LN32Receiver,prepare_learning
from h06r_cycles123_connection import Cycle123Receiver
q=np.memmap(W.parent/'ln31_source_recovery/month05.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')[:12000]
m=json.loads((W/'h06r4klm_native_witness/native_routes.json').read_text());lanes=[dict(key=k['key'],teacher=k['teacher'],paths=[]) for k in m['lanes']]
front=Cycle123Receiver(q,5,len(q),[],lanes);parent=LN2629Receiver(front);parent.connect();r=LN32Receiver(parent);receipt=r.connect()
refs=np.loadtxt(W.parent/'ln31_source_recovery/LN_FULL_RECONSTRUCTION/target05.txt',dtype='i8',ndmin=2);v=r.attach_original_reference(refs);jobs=prepare_learning([r],None,int(q['t'][-1])+1);receipt.update(domain='original_reference_only',known_labels=int(v['known'].sum()),known_negatives=int((v['known']&~v['y']).sum()),original_stage_one_jobs=len(jobs['adjudicators'])+len(jobs['selectors']),nonempty_jobs=sum(x['arguments'] is not None for k in ('adjudicators','selectors') for x in jobs[k].values()),posterior_selector_dependencies=list(jobs['posterior_dependencies']),full_source_month_set=jobs['full_source_month_set']);assert receipt['nonempty_jobs']>0 and len(jobs['posterior_dependencies'])==2
(W/'ln32_original_reference_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))

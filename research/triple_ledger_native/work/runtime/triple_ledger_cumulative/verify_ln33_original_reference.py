import json
import numpy as np
from ln26_29_connection import W,LN2629Receiver
from ln32_complete_connection import LN32Receiver,prepare_learning
from h06r_cycles123_connection import Cycle123Receiver
q=np.memmap(W.parent/'ln31_source_recovery/month05.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')[:12000]
m=json.loads((W/'h06r4klm_native_witness/native_routes.json').read_text());lanes=[dict(key=k['key'],teacher=k['teacher'],paths=[]) for k in m['lanes']]
front=Cycle123Receiver(q,5,len(q),[],lanes);parent=LN2629Receiver(front);parent.connect()
from ln33_complete_connection import LN33Receiver,prepare_learning
from ln26_29_connection import func, D, predict
from ln31_complete_connection import basefeat
p=parent.parent_expert[1];t=parent.parent_expert[0]['t'];j=np.searchsorted(q['t'],t,'right')-1;base=basefeat(t,p);window=func('LN31','uncertain_state.py','window',jit=True);feat=func('LN31','uncertain_state.py','features',dict(window=window));x=np.column_stack([base,feat(t,p,q['b'][j],q['a'][j])]);uv=np.column_stack([predict(D('LN31')/f'uncertain{k}.txt',x) for k in range(2)]).astype('f4');r=LN33Receiver(parent,base,uv);receipt=r.connect()
refs=np.loadtxt(W.parent/'ln31_source_recovery/LN_FULL_RECONSTRUCTION/target05.txt',dtype='i8',ndmin=2);v=r.attach_original_reference(refs);jobs=prepare_learning([r],None,int(q['t'][-1])+1);receipt.update(domain='original_reference_only',known_labels=int(v['known'].sum()),known_negatives=int((v['known']&~v['y']).sum()),nonempty_jobs=sum(x['arguments'] is not None for x in jobs['selectors'].values()),full_source_month_set=jobs['full_source_month_set']);assert receipt['nonempty_jobs']==2
(W/'ln33_original_reference_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))

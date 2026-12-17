"""Targeted saved native and original prior-source interface witness, no fitting."""
import json,hashlib,ast,numpy as np
from collections import Counter
from plerci01_03_connection import InitialReceiver,W,WIDTH,OUT,source_arguments,qload
from plerci_sequence_connection import SequenceReceiver
from h06r_cycles123_connection import Cycle123Receiver
q=qload(2)[:30000];pin=json.loads((W/'plerci_sequence_receipt.json').read_text());assert hashlib.sha256(memoryview(q)).hexdigest()==pin['quote_prefix_hash']
with np.load(W/'original_v16/policy_decisions_1_2.npz',allow_pickle=False) as a:
 f=a['f'];ix=np.searchsorted(f,len(q)-1,'left');ch=np.where(np.unpackbits(a['R99_unified_chosen'])[:ix],np.unpackbits(a['R99_unified_sell'])[:ix],-1).astype('i1');f=f[:ix][ch>=0];ch=ch[ch>=0];ff=np.repeat(f,2);ss=np.tile(np.array([0,1],'i1'),len(f));assert hashlib.sha256(ff.tobytes()+ss.tobytes()+ch.tobytes()).hexdigest()==pin['schedule_hash']
front=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness')
with np.load(W/'h06r4klm_native_witness/native_arrays.npz',allow_pickle=False) as a:ref={tuple(v['identity']):a[f'{i}_ref_exit'] for i,v in enumerate(front.records)}
s=SequenceReceiver(front,f,ref)
for lane in front.lane_map:
 key=ast.literal_eval(lane['key']);s.lanes[key]=dict(teacher=tuple(lane['teacher']),paths=[s.packet(i) for i in lane['paths']])
from range03_04_connection import Range0304Receiver
from range05_independent_connection import Range05Independent
r=Range0304Receiver(s);r.connect();new=Range05Independent(r);out=new.prepare();assert out['recipient_origins']==54 and out['recipient_lanes']==30 and out['learner_bindings']>0
print(out,flush=True);(W/'range05_independent_receipt.json').write_text(json.dumps(out,indent=2)+'\n')
if new.month>1:
    from collections import Counter
    stats=Counter()
    for key in new.lanes:
        p=new.proposal_packet(key,dict(heads=new.source.head[new.month]),diagnostic=True)
        assert np.isfinite(p['x']).all() and np.isfinite(p['xx']).all() and np.isfinite(p['y']).all() and p['reference_only']
        stats.update(proposal_reference_rows=len(p['f']),proposal_reference_known=int(p['valid'].sum()),proposal_feature_interfaces=1)
    out.update(stats);out['native_proposal_fit_bindings']=0;out['proposal_policy_warmup']=new.month<=2
    print(dict(stats),flush=True);(W/'range05_independent_receipt.json').write_text(json.dumps(out,indent=2)+'\n')
from range_directional_teacher_connection import DirectionalTeachers
teachers=DirectionalTeachers(new);rr=teachers.build();print('directional',rr,flush=True);(W/'range_directional_teacher_receipt.json').write_text(json.dumps(rr,indent=2)+'\n');assert rr['origins']==54 and rr['directional_bindings']>0

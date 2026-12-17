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
from range01_native_connection import Range01Receiver
from range01_teacher_connection import Range01Learning
r=Range01Receiver(s);r.connect();learn=Range01Learning(r);out=learn.prepare();cut=int(q['t'][-1])+1
out.update(teacher_bindings=sum(learn.teacher_arguments(k,cut) is not None for k in learn.jobs),progression_bindings=sum(learn.progression_arguments(k,cut,r.cut) is not None for k in learn.jobs),fit_called=False,authority_changed=False)
assert out['origins']==54 and out['teacher_bindings']>0
print(out,flush=True);(W/'range01_teacher_native_receipt.json').write_text(json.dumps(out,indent=2)+'\n')

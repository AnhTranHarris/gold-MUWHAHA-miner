"""Attach new feedback to the original capital receiver on its exact saved schedule.
No replay of previous native engines; no prior model validation loop."""
import json,hashlib
from plerci_longitudinal_feedback import *
from h06r_cycles123_connection import Cycle123Receiver
from plerci_capital_connection import CapitalReceiver
from plerci_sequence_connection import SequenceReceiver
q=qload(2)[:30000];front=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness');h=BookFeedback(front)
# Archived original route is the same source already certified by the previous
# ordinary sequence receipt. Recover its offer schedule without new inference.
with np.load(W/'original_v16/policy_decisions_1_2.npz') as a:
 f=a['f'];i=np.searchsorted(f,len(q)-1,'left');chosen=np.unpackbits(a['R99_unified_chosen'])[:i].astype(bool);s=np.unpackbits(a['R99_unified_sell'])[:i][chosen].astype('i1');f=f[:i][chosen]
previous=json.loads((W/'plerci_sequence_receipt.json').read_text());assert hashlib.sha256(np.repeat(f,2).tobytes()+np.tile(np.array([0,1],'i1'),len(f)).tobytes()+s.tobytes()).hexdigest()==previous['schedule_hash'];assert hashlib.sha256(memoryview(q)).hexdigest()==previous['quote_prefix_hash']
with np.load(W/'h06r4klm_native_witness/native_arrays.npz') as a:exits={tuple(r['identity']):a[f'{i}_ref_exit'] for i,r in enumerate(front.records)}
seq=SequenceReceiver(front,f,exits);capital=CapitalReceiver(seq);capital.connect();r=attach_capital_feedback(h,capital);assert r['recipient_origins']==54 and r['unique_paths']==195
r.update(fit_called=False,authority_changed=False,scope='same preserved 30k native witness; capital event coordinates and longitudinal source-specific context')
(W/'plerci_capital_feedback_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))

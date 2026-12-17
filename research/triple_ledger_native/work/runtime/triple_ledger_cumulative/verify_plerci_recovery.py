"""Focused original source and saved native recipient witness; no fitting."""
import json,hashlib,numpy as np,ast
from collections import Counter
from plerci_recovery_connection import *
from h06r_cycles123_connection import Cycle123Receiver
q=qload(2)[:30000];pin=json.loads((W/'plerci_sequence_receipt.json').read_text());assert hashlib.sha256(memoryview(q)).hexdigest()==pin['quote_prefix_hash']
with np.load(W/'original_v16/policy_decisions_1_2.npz',allow_pickle=False) as a:
    f=a['f'];ix=np.searchsorted(f,len(q)-1,'left');ch=np.where(np.unpackbits(a['R99_unified_chosen'])[:ix],np.unpackbits(a['R99_unified_sell'])[:ix],-1).astype('i1');f=f[:ix][ch>=0];ch=ch[ch>=0]
    ff=np.repeat(f,2);ss=np.tile(np.array([0,1],'i1'),len(f));assert hashlib.sha256(ff.tobytes()+ss.tobytes()+ch.tobytes()).hexdigest()==pin['schedule_hash']
front=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness')
with np.load(W/'h06r4klm_native_witness/native_arrays.npz',allow_pickle=False) as a:ref={tuple(v['identity']):a[f'{i}_ref_exit'] for i,v in enumerate(front.records)}
s=SequenceReceiver(front,f,ref)
for lane in front.lane_map:
    key=ast.literal_eval(lane['key']);s.lanes[key]=dict(teacher=tuple(lane['teacher']),paths=[s.packet(i) for i in lane['paths']])
r=RecoveryReceiver(s);out=r.connect();assert out['recipient_origins']==54 and out['recipient_lanes']==30
# Explicit interface-only weight, never use this value as a learned prior.
counts=Counter()
for k,ps in r.lanes.items():
    origin=tuple(s.lanes[k]['teacher']);assert not r.fit_arguments(k,int(q['t'][0]),prior_weight=0.,prior_weight_maturity=-1,prior_origin=origin)
    b=r.fit_arguments(k,int(q['t'][-1])+1,prior_weight=0.,prior_weight_maturity=int(q['t'][0])-1,prior_origin=origin)
    if b:counts[str(origin[0])]+=len(b['calls']);assert b['Y'].shape[1]==12
out.update(native_argument_fixture_bindings_by_book=dict(counts),native_weight_fixture_only=True,schedule_hash=pin['schedule_hash'],quote_prefix_hash=pin['quote_prefix_hash'])
print('NATIVE',json.dumps(out),flush=True)
(W/'plerci04_07_native_receipt.json').write_text(json.dumps(out,indent=2)+'\n')
source=[]
for month in (3,4,5):
    b,t=historical_arguments(month);source.append(t);print('HISTORICAL',t,flush=True);del b
(W/'plerci04_07_source_receipt.json').write_text(json.dumps(dict(source=source,fit_called=False,authority_changed=False),indent=2)+'\n')

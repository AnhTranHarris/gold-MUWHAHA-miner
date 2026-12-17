"""Use retained 30k ordinary native ledger witness and exact same schedule."""
import argparse,json,hashlib
from plerci_sequence_connection import *
from v12_full_month_inputs_archive_parity import schedule,StreamingV16,QT
p=argparse.ArgumentParser();p.add_argument('--raw',required=True);a=p.parse_args();full=np.memmap(a.raw,QT,'r');q=full[:30000];f,s,c,_=schedule(2,q,W.parent/'tl_gram_scratch',StreamingV16());pin=json.loads((W.parent/'tl_full_v12_cache/m02_30000/progress.json').read_text())['identity'];assert hashlib.sha256(f.tobytes()+s.tobytes()+c.tobytes()).hexdigest()==pin['anchors'];assert hashlib.sha256(memoryview(q)).hexdigest()==pin['quote_sha'];front=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness');
with np.load(W/"h06r4klm_native_witness/native_arrays.npz",allow_pickle=False) as arrays: exits={tuple(v["identity"]):arrays[f"{i}_ref_exit"] for i,v in enumerate(front.records)}
r=SequenceReceiver(front,f[::2],exits);d=r.connect();assert d['recipient_origins']==54 and d['recipient_lanes']==30 and d['events']>0 and d['frozen_probability_rows']>0
n=Counter();b=Counter();forbidden=0
for key,lane in r.lanes.items():
    assert not r.fit_arguments(key,int(q['t'][0]));calls=r.fit_arguments(key,int(q['t'][-1])+1);n.update(calls.keys());b[lane['teacher'][0]]+=len(calls)
d.update(deferred_binding_names=dict(n),deferred_bindings_by_book=dict(b),schedule_hash=pin['anchors'],quote_prefix_hash=pin['quote_sha'],source_scope='ordinary saved February native paths; no full cumulative replay; virtual labels are matured comparators, not actual account outcomes; no same-month OOF joint inputs')
(W/'plerci_sequence_receipt.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(d,indent=2))

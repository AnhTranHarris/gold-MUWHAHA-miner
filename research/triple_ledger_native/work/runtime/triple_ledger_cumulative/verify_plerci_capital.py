"""Focused new connections only: separate actual account journal and saved recipient tape."""
import hashlib,json
from plerci_capital_connection import *
from v12_full_month_inputs_archive_parity import schedule,StreamingV16,QT
full=np.memmap(W.parent/'tl_range05_scratch/raw/month02.bin',QT,'r');a=full[:35116]
with np.load(W/'plerci_chain_native_actual_fixture.npz',allow_pickle=False) as z:
    assert hashlib.sha256(memoryview(a)).hexdigest()==str(z['quote_hash']);o=z['out'];f0=z['f'];chain=ActualChain(a,f0,o,2,complete_journal=True);assert chain.cash.sum()==round(z['st'][0]-50000)
    c=chain.observe(f0[::2]-1);assert np.all((c['count']>=0)&(c['count']<=len(chain.u)));assert np.array_equal(c['state'],chain.states[c['count']]);assert chain.prior is None
    chainstats=dict(closes=len(chain.u),net_cents=int(chain.cash.sum()),queries=len(c['state']),states=int(len(np.unique(c['state']))),initial_state=int(chain.states[0]),prior_available=False,quote_count=len(a),source_scope='complete focused native account journal, 500 USD / 500 leverage; no daily reset fit')
q=full[:30000];f,s,ch,_=schedule(2,q,W.parent/'tl_gram_scratch',StreamingV16());pin=json.loads((W.parent/'tl_full_v12_cache/m02_30000/progress.json').read_text())['identity'];assert hashlib.sha256(f.tobytes()+s.tobytes()+ch.tobytes()).hexdigest()==pin['anchors'];assert hashlib.sha256(memoryview(q)).hexdigest()==pin['quote_sha'];front=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness')
with np.load(W/'h06r4klm_native_witness/native_arrays.npz',allow_pickle=False) as arrays:exits={tuple(v['identity']):arrays[f'{i}_ref_exit'] for i,v in enumerate(front.records)}
# Different accounts: do not attach the new 35k cash journal to this 30k saved witness.
r=CapitalReceiver(SequenceReceiver(front,f[::2],exits));d=r.connect();assert d['recipient_origins']==54 and d['recipient_lanes']==30 and d['entry_reference_rows']==1443
counts=Counter();by=Counter()
for key,lane in r.lanes.items():
    assert not r.fit_arguments(key,int(q['t'][0]));calls=r.fit_arguments(key,int(q['t'][-1])+1);counts.update(calls.keys());by[lane['teacher'][0]]+=len(calls)
d.update(deferred_bindings=dict(counts),deferred_bindings_by_book=dict(by),actual_chain=chainstats,scope='30k saved native path fixture; separate 35116-quote Actual journal for sequence contexts; no counterfactual account cash; no full cumulative replay; no original complete paired opportunity/wait teacher population',fit_called=False)
# Validate original restored banks' source-specific existence, without running fitting.
b=CapitalBank(3);assert {'entry','exit','opportunity','wait'}==set(b.models);b4=CapitalBank(4);assert 'exit' in b4.incomplete and 'exit' not in b4.models
(W/'plerci_capital_receipt.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(d,indent=2))

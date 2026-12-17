"""One focused native source witness; no fitting, no test of untrained banks."""
import ast,json,hashlib,tempfile
from pathlib import Path
import numpy as np
from h06r_cycles123_connection import Cycle123Receiver, W, freeze
from plerci_sequence_connection import SequenceReceiver
from range03_04_connection import Range0304Receiver
from range05_independent_connection import Range05Independent
from range05_proposal_receiver import ProposalReceiver,load_history,reopen_history,KINDS,POLICIES,split
raw=W.parent/'tl_range05_scratch/raw/month02.bin';pins={Path(n).name:h for h,n in (line.split() for line in (W/'original_hft/HybridGate_ENTRY_FREEZE_V21_20261128/audit/RAW_QUOTES.sha256').read_text().splitlines())}
with raw.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==pins[raw.name]
q=np.memmap(raw,freeze.Q,'r');front=Cycle123Receiver.from_saved(q,W/'h06r4klm_native_witness')
with np.load(W/'h06r4klm_native_witness/native_arrays.npz',allow_pickle=False) as a:ref={tuple(v['identity']):a[f'{i}_ref_exit'] for i,v in enumerate(front.records)}
with np.load(W/'original_v16/policy_decisions_1_2.npz',allow_pickle=False) as a:
 f=a['f'];ix=np.searchsorted(f,len(front.q)-1,'left');ch=np.where(np.unpackbits(a['R99_unified_chosen'])[:ix],np.unpackbits(a['R99_unified_sell'])[:ix],-1).astype('i1');f=f[:ix][ch>=0]
s=SequenceReceiver(front,f,ref)
for lane in front.lane_map:
 key=ast.literal_eval(lane['key']);s.lanes[key]=dict(teacher=tuple(lane['teacher']),paths=[s.packet(i) for i in lane['paths']])
r=Range0304Receiver(s);r.connect();rr=Range05Independent(r);rr.prepare();p=ProposalReceiver(rr);out=p.connect();assert out['recipient_origins']==54 and out['recipient_lanes']==30 and out['paired_menu_by_book']['0']==0
with tempfile.TemporaryDirectory() as d:
 path=Path(d)/'native.npz';out.update(p.publish(path));key=next(iter(p.jobs));a,meta=load_history(path,key)
 for field,arr in a.items():np.testing.assert_array_equal(arr,rr.lanes[key]['objective'][field])
 with path.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 restored=reopen_history(path,key,q,h);assert restored.month==p.month and not restored.complete
 for key in p.jobs:
  a=rr.lanes[key]['objective'];tr,ca=split(a);assert not (tr&ca).any();assert np.all(p.reference[key]==-1)
  for kind,penalty in POLICIES:
   v=p.policy(key,None,None,kind,penalty);np.testing.assert_array_equal(v['side'],a['s']);np.testing.assert_array_equal(v['request'],a['rq']);assert np.all(v['nomination']==-1)
  try:p.prepare(key,dict(heads=rr.source.head[2],lane=key,domain='historical_reference',fit_through_ms=0));raise AssertionError('historical bank accepted')
  except ValueError:pass
out.update(source_quote_sha256=pins[raw.name],month=front.month,quote_frontier=front.cutoff,warmup_exact=True,reference_bank_rejection=True,history_roundtrip=True,fit_executed=False,ordinary_cumulative_replayed=False)
(W/'range05_proposal_receiver_receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2),flush=True)

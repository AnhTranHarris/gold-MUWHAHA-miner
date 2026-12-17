"""Focused direct journal witness: preserved account journal + original reference book engine.
Not a cumulative replay, no fit. Independent fixture population distinguished from
original saved H06R lane paths; only its own admission records supply labels.
"""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import ctypes as C,hashlib,json
import numpy as np
from pathlib import Path
from ln31_native_journal import NativeJournal
from ln31_complete_connection import LN31CompleteReceiver
from ln26_29_connection import W,LN2629Receiver
# Load the exact three pure original functions, avoiding unrelated PLERCI imports.
import ast
from h06r4c_pretraining import gaps
def original_fn(path,name,env):
 node=next(n for n in ast.parse(Path(path).read_text()).body if isinstance(n,ast.FunctionDef) and n.name==name)
 exec(compile(ast.Module(body=[node],type_ignores=[]),path,'exec'),env);return env[name]
cash=original_fn('plerci_sequence_connection.py','cash',dict(np=np))
native_book_records=original_fn('plerci_opportunity_teacher_connection.py','native_book_records',dict(np=np,gaps=gaps,cash=cash))
from h06r_cycles123_connection import Cycle123Receiver
p=W.parent/'tl_range05_scratch/raw/month02.bin';q=np.memmap(p,np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]),'r')[:35116]
z=dict(np.load(W/'plerci_chain_native_actual_fixture.npz'));assert hashlib.sha256(memoryview(q)).hexdigest()==str(z['quote_hash'])
ids=np.flatnonzero(z['out'][:,0]==1);o=z['out'][ids];units=o[:,16];a=np.ascontiguousarray(np.column_stack([z['f'][ids],np.where(o[:,14],o[:,1],-1),z['s'][ids],units,np.where(o[:,14],o[:,5]//units,0)]),'i8')
d=np.empty((len(ids),23),'i8');l=np.empty_like(d);lib=C.CDLL(str(W/'plerci_native_book_reference.so'));fn=lib.ledger_reference;P=C.c_void_p;fn.argtypes=[P,C.c_int,P,C.c_int,P,P];fn.restype=C.c_int;assert fn(q.ctypes.data,len(q),a.ctypes.data,len(a),d.ctypes.data,l.ctypes.data)==len(a)
rows=native_book_records(q,z['f'],z['s'],z['out'],d,l)
journal=NativeJournal(q,z['f'],z['s'],z['out'],rows,complete_journal=True)

from ln20_25_journal_learning import LN2025JournalLearning,S20
m=json.loads((W/'h06r4klm_native_witness/native_routes.json').read_text())
r=LN2025JournalLearning(journal,m['lanes']);receipt=r.connect();jobs=0
for key in r.routes:
 for n in range(20,26):
  a=r.prepare_fold(key,n,2,frontier=journal.cutoff)
  for j in a.values():
   assert not j['fit_ready'] and j['source_script'].is_file();jobs+=1
  if n==25:assert 'phase_context' in r.prepare_fold(key,n,3,frontier=journal.cutoff)
# One frozen reference-only invocation per book, not independently fitted banks.
for b in range(3):
 key=next(k for k,v in r.routes.items() if v[0]==b)
 bank={k:S20/(k+'.txt') for k in ('control_aux','micro_supervised','forecast')}
 z=r.prepare_innovation(key,2,bank_paths=bank,bank_months={'control_aux':(1,2,3,4),'micro_supervised':(1,2,3,4),'forecast':(1,2)},frontier=journal.cutoff,reference_only=True)
 receipt.setdefault('frozen_reference_innovation_rows',{})[str(b)]=len(z['innovation']['inputs']['innov02.bin'])
 assert z['innovation']['reference_only'] and not z['innovation']['fit_ready']
receipt['deferred_fit_jobs_month02']=jobs
assert receipt['recipient_origins']==54 and receipt['recipient_lanes']==30
assert all(v['negative']>0 for b in receipt['books'].values() for v in b.values())
(W/'ln20_25_journal_learning_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))

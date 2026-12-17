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

from ln14_r1_connection import publish,Month,LANES,VARIANTS,COLS,fit_plan,fit_bank,causal_memory,design,_forward
import tempfile
archive=W.parent/'TL_V16_MASK_REPAIR_WORK/archives/R9_FEB_SEP_COINEXX_244372_OUTCOME_ALIGNED_MERGE_V1_20261122.zip'
with tempfile.TemporaryDirectory() as td:
 path=Path(td)/'month02_diagnostic.npz';proof=publish(journal,2,p,len(q)-1,path,role_archive=archive);m=Month.load(path)
 plans=[fit_plan([m],k,diagnostic=True) for k in LANES];assert all(len(v['variants'])==17 for v in plans)
 assert set(np.unique(m.arrays['reference_role']))=={-1,0,1};proof['source_role_class_counts']={str(k):int((m.arrays['reference_role']==k).sum()) for k in (0,1)}
 assert all(b['positive']>0 and b['negative']>0 for b in proof['book_counts'].values())
 # Only synthetic arithmetic witnesses for the newly rebuilt unfitted model
 # formulas; these are NOT learned forecasts or source evidence. No fitting.
 x=m.arrays['geometry'][:64];t=m.arrays['decision_ms'][:64];p0=np.tile(np.array([.18,.35,.61,.79],'f4'),(len(x),1));r=np.full(len(x),.4,'f4');mem,st=causal_memory(t,p0);a,s=causal_memory(t[:32],p0[:32]);b,s=causal_memory(t[32:],p0[32:],s);np.testing.assert_array_equal(np.r_[a,b],mem);n=0
 for name,(family,ix) in VARIANTS.items():
  z=design(name,x,p0,r,mem);width=len(ix) if family in ('mixture','geometric','role_gate') else 1;weights=dict(mu=np.zeros(z.shape[1]),sd=np.ones(z.shape[1]),w0=np.zeros((24,z.shape[1])),b0=np.zeros(24),w1=np.zeros((width,24)),b1=np.zeros(width));v=_forward(name,z,p0,weights);assert len(v)==len(x) and np.isfinite(v).all() and np.all((v>=0)&(v<=1));n+=1
 try:fit_bank([m],LANES[0],Path(td)/'not_authorized')
 except PermissionError:pass
 else:raise AssertionError('training gate')
 assert not (Path(td)/'not_authorized').exists()
 proof.update(deferred_recipient_plans=len(plans),arithmetic_variants_exercised=n,synthetic_arithmetic_only=True,fit_authority_gate_passed=True,recursive_chunk_equivalence=True,driver_replayed=False,independent_forecasts=False)
(W/'ln14_r1_connection_receipt.json').write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps(proof,indent=2))

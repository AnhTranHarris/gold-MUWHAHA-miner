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


from ln14_r1_connection import publish as publish_geometry
from ln02_r1_connection import publish,load,fit_plan,fit_bank,LANES,H,context,make_model,objective
import tempfile, torch
torch.set_num_threads(1)
with tempfile.TemporaryDirectory() as td:
 g=Path(td)/'geometry.npz';p2=Path(td)/'ln02.npz'
 publish_geometry(journal,2,p,len(q)-1,g)
 proof=publish(journal,g,len(q)-1,p2);m=load(p2,g);gg,aa,pp=m
 plans=[fit_plan([m],k,diagnostic=True) for k in LANES]
 assert all(c['event']>0 and c['no_event']>0 and c['buy']>0 and c['sell']>0 for c in proof['book_counts'].values()),proof
 x=gg.arrays['geometry'];t=aa['decision_ms'];y=aa['book0_hazard'][:,0];ids=np.flatnonzero((y>=0).any(1)&aa['market_known'].all(1))[:128];assert len(ids)==128
 v,k=context(x,t,ids);v2,k2=context(x[:ids[-1]+1],t[:ids[-1]+1],ids);np.testing.assert_array_equal(v,v2);np.testing.assert_array_equal(k,k2)
 # Untrained network forward and loss arithmetic only; no fit/backprop/update.
 model=make_model().eval()
 with torch.no_grad():
  out=model(torch.from_numpy(v),torch.from_numpy(k));loss=objective(model,out,torch.from_numpy(y[ids].astype('i8')),torch.from_numpy(aa['market_marks'][ids]),torch.from_numpy(aa['market_known'][ids]));assert torch.isfinite(loss);assert out['hazard'].shape==(len(ids),len(H),3);assert out['marks'].shape==(len(ids),len(H),4)
 try:fit_bank([m],LANES[0],Path(td)/'forbidden')
 except PermissionError:pass
 else:raise AssertionError('training gate')
 assert not (Path(td)/'forbidden').exists()
 proof.update(recipient_plans=len(plans),arithmetic_rows=len(ids),fit_authority_gate_passed=True,causal_prefix_equal=True,driver_replayed=False,original_equivalence=False,untrained_forward_only=True)
(W/'ln02_r1_connection_receipt.json').write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps(proof,indent=2))

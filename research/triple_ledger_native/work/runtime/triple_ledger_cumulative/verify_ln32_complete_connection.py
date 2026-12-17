"""Focused LN32 executable witness, no fitting or full chronological replay."""
import json,hashlib,ctypes as C,ast,sys
from pathlib import Path
import numpy as np
from ln26_29_connection import W,LN2629Receiver
from ln31_native_journal import NativeJournal
from ln32_complete_connection import LN32Receiver,prepare_learning
from h06r_cycles123_connection import Cycle123Receiver
from h06r4c_pretraining import gaps

def original_fn(path,name,env):
 node=next(n for n in ast.parse(Path(path).read_text()).body if isinstance(n,ast.FunctionDef) and n.name==name)
 exec(compile(ast.Module(body=[node],type_ignores=[]),path,'exec'),env);return env[name]

cash=original_fn('plerci_sequence_connection.py','cash',dict(np=np))
native_book_records=original_fn('plerci_opportunity_teacher_connection.py','native_book_records',dict(np=np,gaps=gaps,cash=cash))
p=W.parent/'tl_range05_scratch/raw/month02.bin';q=np.memmap(p,np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]),'r')[:35116]
z=dict(np.load(W/'plerci_chain_native_actual_fixture.npz'));assert hashlib.sha256(memoryview(q)).hexdigest()==str(z['quote_hash'])
ids=np.flatnonzero(z['out'][:,0]==1);o=z['out'][ids];units=o[:,16];a=np.ascontiguousarray(np.column_stack([z['f'][ids],np.where(o[:,14],o[:,1],-1),z['s'][ids],units,np.where(o[:,14],o[:,5]//units,0)]),'i8')
d=np.empty((len(ids),23),'i8');l=np.empty_like(d);lib=C.CDLL(str(W/'plerci_native_book_reference.so'));fn=lib.ledger_reference;P=C.c_void_p;fn.argtypes=[P,C.c_int,P,C.c_int,P,P];fn.restype=C.c_int;assert fn(q.ctypes.data,len(q),a.ctypes.data,len(a),d.ctypes.data,l.ctypes.data)==len(a)
rows=native_book_records(q,z['f'],z['s'],z['out'],d,l)
q=q[:12000];journal=NativeJournal(q,z['f'],z['s'],z['out'],rows,complete_journal=True)
m=json.loads((W/'h06r4klm_native_witness/native_routes.json').read_text());records=[]
for r in rows:
 if r['ready']>=len(q):continue
 i,b,s=r['identity'];records.append(dict(r,book=b,side=s,reference=-1,reference_known=np.zeros(3,bool),reference_cash=np.zeros(3,'i8')))
lanes=[dict(key=k['key'],teacher=k['teacher'],paths=[i for i,r in enumerate(records) if (r['book'],r['side'])==tuple(k['teacher'])]) for k in m['lanes']]
front=Cycle123Receiver(q,2,len(q),records,lanes);parent=LN2629Receiver(front);parent.connect();receiver=LN32Receiver(parent,journal=journal);r=receiver.connect();assert r['original_policy_variants']==13 and r['recipient_lanes']==30 and r['recipient_origins']==54
r['known_delivered']=sum(len(receiver.read(k,int(q['t'][-1])+1)['labels']) for k in receiver.routes)
assert r['known_delivered']>0
# February is diagnostic only; original learner explicitly excludes it.
try:prepare_learning([receiver],0,int(q['t'][-1])+1)
except ValueError:pass
else:raise AssertionError('out-of-domain month accepted')
r['month02_exclusion_enforced']=True
(W/'ln32_complete_connection_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2),flush=True)

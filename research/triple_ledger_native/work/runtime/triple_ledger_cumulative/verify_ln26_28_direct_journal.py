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
# Separate focused mode avoids rerunning the already exercised LN26–29 chain.
import sys
if '--early-only' in sys.argv:
 from ln31_complete_connection import NativeLearningInputs
 q=q[:8000];j=NativeJournal(q,z['f'],z['s'],z['out'],rows,complete_journal=True)
 a=NativeLearningInputs(2,q,j);cut=int(q['t'][-1])+1
 n=sum(v['original_contract']['arguments'] is not None for b in range(3) for s in range(2) for v in a.read(b,s,cut).values());assert n>0
 r=dict(quote_rows=len(q),one_second_candidate_rows=len(a.t),original_geometry_modes=list(a.x),book_side_bindings=n,known_negative={str(b):int((v['known']&~v['y']).sum()) for b,v in a.batches.items()},fit_called=False)
 (W/'ln31_early_clock_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2));sys.exit(0)
# Construct the exact six own + reciprocal side recipient inventory from the
# existing lane topology, but use only this account journal's paths.
m=json.loads((W/'h06r4klm_native_witness/native_routes.json').read_text());records=[]
for r in rows:
 i,b,s=r['identity'];records.append(dict(r,book=b,side=s,reference=-1,reference_known=np.zeros(3,bool),reference_cash=np.zeros(3,'i8')))
lanes=[dict(key=k['key'],teacher=k['teacher'],paths=[i for i,r in enumerate(records) if (r['book'],r['side'])==tuple(k['teacher'])]) for k in m['lanes']]
front=Cycle123Receiver(q,2,len(q),records,lanes);parent=LN2629Receiver(front);parent.connect()
from ln26_authority_learning import LN26AuthorityLearningReceiver,HEADS
from ln27_28_competing_learning import LN2728LearningReceiver,HEAD27,HEAD28
r26=LN26AuthorityLearningReceiver(parent,journal);a=r26.connect();r28=LN2728LearningReceiver(parent,journal);b=r28.connect()
assert a['recipient_origins']==b['recipient_origins']==54 and a['recipient_lanes']==b['recipient_lanes']==30
counts={}
for book in range(3):
    rows26=r26.books[book];x,y=r28.books[book];groups={'LN26':rows26,'LN27':x,'LN28':{(side,n):v for side,d in y.items() for n,v in d.items()}}
    counts[str(book)]={}
    for name,d in groups.items():
        for p in d.values():
            assert np.all(p['y'][~p['known']]==-1) and np.all(p['maturity_ms'][p['known']]<q['t'][-1])
        neg=sum(int((v['y']==0).sum()) for v in d.values());pos=sum(int((v['y']>0).sum()) for v in d.values());assert neg>0
        counts[str(book)][name]={'positive':pos,'negative':neg,'head_packets':len(d)}
    assert all(not (v['y']>0).any() for (g,n),v in rows26.items() if g in ('rank','full') and n!='pooled')
    assert all(not (d[n]['y']>0).any() for d in y.values() for n in ('first','subsequent'))
for receiver,heads in ((r26,HEADS),(r28,HEAD27+HEAD28)):
    for key in receiver.routes:
        for n in heads:
            v=receiver.read(key,n,int(q['t'][-1])+1);assert (v['y']>=0).all() and not v['fit_ready']
jobs={}
for book in range(3):
    assert r26.prepare_native_fold(book,2,frontier=int(q['t'][-1]))=={}
    x=r26.prepare_native_fold(book,2,frontier=int(q['t'][-1]),diagnostic=True)
    y=r28.prepare_native_fold(book,2,*[np.random.default_rng(n) for n in (2701,2703,2801,2804)],frontier=int(q['t'][-1]),diagnostic=True)
    early=r28.prepare_native_fold(book,2,*[np.random.default_rng(n) for n in (2701,2703,2801,2804)],frontier=int(q['t'][-1]));assert set(early)==set(HEAD27[:4])
    assert len(x)==39 and len(y)==20 and all(not v['fit_ready'] for v in list(x.values())+list(y.values()))
    assert all(len(v['X'])==len(v['y'])==len(v['weight']) and np.isfinite(v['weight']).all() for v in list(x.values())+list(y.values()))
    jobs[str(book)]={'LN26_diagnostic_heads':len(x),'LN27_28_diagnostic_heads':len(y),'LN27_early_original_heads':len(early),'sampled_rows':sum(len(v['y']) for v in list(x.values())+list(y.values()))}
receipt=dict(quote_rows=len(q),recipient_lanes=30,recipient_origins=54,counts=counts,original_deferred_sampling=jobs,fit_called=False,native_role_positives_unavailable=True,full_population=False)
(W/'ln26_28_direct_journal_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))

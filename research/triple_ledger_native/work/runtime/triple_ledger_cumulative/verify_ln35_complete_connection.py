"""Focused source and saved journal witness only; no fitting or training-state update."""
import ast,ctypes as C,hashlib,json
from types import SimpleNamespace
from pathlib import Path
import numpy as np
from ln26_29_connection import W
from ln31_native_journal import NativeJournal
from ln35_complete_connection import LN35Receiver,prepare_learning,original_scan,original_forecast,fixed_correction
from h06r4c_pretraining import gaps

def original_fn(path,name,env):
    node=next(n for n in ast.parse(Path(path).read_text()).body if isinstance(n,ast.FunctionDef) and n.name==name)
    exec(compile(ast.Module(body=[node],type_ignores=[]),path,'exec'),env);return env[name]
cash=original_fn('plerci_sequence_connection.py','cash',dict(np=np))
records=original_fn('plerci_opportunity_teacher_connection.py','native_book_records',dict(np=np,gaps=gaps,cash=cash))
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);tape=np.memmap(W.parent/'tl_range05_scratch/raw/month02.bin',Q,'r');q=tape[:35116];z=dict(np.load(W/'plerci_chain_native_actual_fixture.npz'));assert hashlib.sha256(memoryview(q)).hexdigest()==str(z['quote_hash'])
ids=np.flatnonzero(z['out'][:,0]==1);o=z['out'][ids];units=o[:,16];a=np.ascontiguousarray(np.column_stack([z['f'][ids],np.where(o[:,14],o[:,1],-1),z['s'][ids],units,np.where(o[:,14],o[:,5]//units,0)]),'i8');d=np.empty((len(ids),23),'i8');l=np.empty_like(d);lib=C.CDLL(str(W/'plerci_native_book_reference.so'));fn=lib.ledger_reference;P=C.c_void_p;fn.argtypes=[P,C.c_int,P,C.c_int,P,P];fn.restype=C.c_int;assert fn(q.ctypes.data,len(q),a.ctypes.data,len(a),d.ctypes.data,l.ctypes.data)==len(a)
rows=records(q,z['f'],z['s'],z['out'],d,l);j=NativeJournal(q,z['f'],z['s'],z['out'],rows,complete_journal=True)
lanes=json.loads((W/'h06r4klm_native_witness/native_routes.json').read_text())['lanes'];routes={ast.literal_eval(k['key']):tuple(k['teacher']) for k in lanes}
r=LN35Receiver(q,2,j,routes);receipt=r.connect();cut=int(q['t'][-1])+1
receipt['native_deliveries']=sum(len(r.read(k,cut)['labels']) for k in routes);assert receipt['recipient_lanes']==30 and receipt['recipient_origins']==54 and receipt['reference_policy_variants']==20 and receipt['feedback_policy_variants']==9
assert receipt['native_paired_rows']['0']==0
# Check original fixed-time arithmetic on actual quote-derived source rows. This
# witness supplies the already-frozen original full forecast as a diagnostic
# earlier value, not an adaptive fit or new model bank. Deferred true feedback
# must be passed by the caller after separate authorization.
ix=np.arange(0,len(r.a),max(1,len(r.a)//50));query=r.a[ix];base=r.base[ix];side=np.where(base[:,1,0]>=base[:,1,1],1,-1).astype('i1')
p=fixed_correction(query['t'],query,base,np.empty(0,'i8'),np.empty((0,2),'f4'),side);assert len(p)==17 and np.array_equal(p['original'],side);receipt['fixed_policy_function_variants']=len(p)
# Real archived fit-day prefix, separate original reference domain, no fake
# native support. Use original day block and sampling on genuine source quotes.
qt=tape['t'];days=np.unique(qt//86400000);day=next(int(x) for x in days if x%5>=2 and np.searchsorted(qt,(x+1)*86400000)-np.searchsorted(qt,x*86400000)>80000)
start=int(np.searchsorted(qt,day*86400000));q2=tape[start:start+80000];a2=original_scan(q2);r2=SimpleNamespace(month=2,a=a2,reference_y=a2['y'].copy());r2.reference_y[a2['fill']+32000>=q2['t'][-1]]=np.nan
jobs=prepare_learning([r2],None,int(q2['t'][-1])+1);receipt['reference_fit_rows']={n:len(v['labels']) for n,v in jobs['jobs'].items()};receipt['reference_fit_bound_heads']=sum(v['arguments'] is not None for v in jobs['jobs'].values());assert receipt['reference_fit_bound_heads']>0
receipt['native_fit_day_heads']={str(b):sum(v['arguments'] is not None for v in prepare_learning([r],b,cut)['jobs'].values()) for b in range(3)}
receipt['source_diagnostic_only']=True;receipt['loss_features_shared_original_profit_geometry']=False;receipt['adverse_geometry_distinct_rows']=int(np.any(r.native['x'][:,32:]!=r.adverse['x'][:,32:],axis=1).sum());assert receipt['adverse_geometry_distinct_rows']>0;receipt['native_fixed_query_integration_tested']=False
(W/'ln35_complete_connection_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))

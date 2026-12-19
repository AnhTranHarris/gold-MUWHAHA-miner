"""Independent WU27 engineering QC: no order decisions or prefix replay."""
import argparse,csv,ctypes as C,hashlib,json,tempfile
from pathlib import Path
import numpy as np
from warm_lifecycle.component_checkpoint import load,NAMES,bindings
from warm_lifecycle.recovery_boundary import digest

Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--run',type=Path,required=True);p.add_argument('--control',type=Path,required=True)
    p.add_argument('--binary',type=Path,required=True);p.add_argument('--tape',type=Path,required=True)
    a=p.parse_args();r=a.run
    scope=digest(json.loads((r/'restart_scope.json').read_text()))
    start,m=load(r/'wu27_components.bin',scope);terminal,t=load(r/'wu27_terminal_components.bin',scope)
    s,e=m['stats']['frontier'],t['stats']['frontier'];n=e-s;slots=m['stats']['native_rows']
    assert n>0 and slots==t['stats']['native_rows']
    assert m['stats']['open_positions']==1
    # Fresh-process verification without constructing a native engine.
    lib=C.CDLL(str(a.binary.resolve()));_,verify,_=bindings(lib)
    si=C.create_string_buffer(start,len(start));ti=C.create_string_buffer(terminal,len(terminal))
    result=(C.c_int64*13)()
    assert verify(si,len(start),slots,result) and dict(zip(NAMES,result))==m['stats']
    assert not verify(si,len(start)-1,slots,result)
    assert verify(ti,len(terminal),slots,result) and dict(zip(NAMES,result))==t['stats']
    # Check hash and model/source scope fail closed before native import.
    with tempfile.TemporaryDirectory() as d:
        bad=Path(d)/'bad.bin';altered=bytearray(start);altered[len(altered)//2]^=1;bad.write_bytes(altered)
        bad.with_suffix('.json').write_text(json.dumps(m))
        try:load(bad,scope);raise AssertionError('corrupted state accepted')
        except ValueError:pass
    try:load(r/'wu27_components.bin','wrong-scope');raise AssertionError('wrong scope accepted')
    except ValueError:pass
    # Observed execution acknowledgements from the CURRENT simulation.
    # These support ledger bookkeeping only; there is no direction prediction.
    events=[]
    with (r/'trades.csv').open(newline='') as f:
        for row in csv.DictReader(f):
            i,fill,exit,side,units,net=(int(row[k]) for k in ('id','fill_ordinal','exit_ordinal','side','units_001_lot','net_cents'));assert net%units==0
            if s<=fill<e:events.append((fill,1,i,side,units,0))
            if s<=exit<e:events.append((exit,0,i,side,units,net//units))
    prog=json.loads((r/'progress.json').read_text())
    for x in prog['recovery_boundary']['positions']:
        if s<=x['fill_ordinal']<e:events.append((x['fill_ordinal'],1,x['engine_id'],x['side'],x['units_001_lot'],0))
    events=np.asarray(sorted(events),dtype='<i8').reshape(-1,6)
    # Map strictly the suffix. No pre-checkpoint quote is read or passed.
    q=np.memmap(a.tape,Q,'r',offset=s*Q.itemsize,shape=(n,))
    advance=lib.hg_wu27_ledger_continue;advance.argtypes=[C.c_void_p,C.c_uint64,C.c_void_p,C.c_uint64,C.c_void_p,C.c_uint64,C.c_void_p,C.c_uint64,C.c_uint64,C.c_void_p];advance.restype=C.c_int
    result=(C.c_int64*8)()
    ok=advance(si,len(start),q.ctypes.data,n,events.ctypes.data,len(events),ti,len(terminal),slots,result)
    state=dict(zip(('first_unseen_ordinal','suffix_quotes','observed_fills','observed_settlements','terminal_actual_resident','terminal_loss_resident','canonical_ledger_bytes','exact'),result))
    print('independent ledger continuation',json.dumps(state),flush=True)
    assert ok==1 and state['exact']==1
    with np.load(r/'native_outputs.npz') as x,np.load(a.control/'native_outputs.npz') as y:
        assert x.files==y.files
        assert all(np.array_equal(x[k],y[k],equal_nan=True) for k in x.files)
        arrays=len(x.files)
    assert (r/'trades.csv').read_bytes()==(a.control/'trades.csv').read_bytes()
    assert (r/'hft08_guard_trace.bin').read_bytes()==(a.control/'hft08_guard_trace.bin').read_bytes()
    print(json.dumps(dict(fresh_process_decode=True,canonical_wire_exact=True,scope_and_content_tamper_rejected=True,truncated_state_rejected=True,independent_ledger_continuation=state,prior_quote_reads=0,native_output_arrays_exact=arrays,settled_trade_journal_exact=True,research_trace_spool_exact=True,whole_runtime_restore=False,checkpoint_stats=m['stats'])))
if __name__=='__main__':main()

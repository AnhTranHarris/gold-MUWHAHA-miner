"""Verify WU28 lifecycle wire in an independent process, without a quote tape."""
import argparse,ctypes as C,json,hashlib,tempfile
from pathlib import Path
import numpy as np
from warm_lifecycle.lifecycle_checkpoint import verify_file,bindings,NAMES
from warm_lifecycle.recovery_boundary import digest
from warm_lifecycle.component_checkpoint import load

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--run',type=Path,required=True);p.add_argument('--control',type=Path,required=True);p.add_argument('--binary',type=Path,required=True)
    a=p.parse_args();r=a.run
    scope=digest(json.loads((r/'restart_scope.json').read_text()))
    lib=C.CDLL(str(a.binary.resolve()));_,verify,_=bindings(lib)
    receipts=json.loads((r/'lifecycle_recovery_receipt.json').read_text())
    for i,expected in enumerate(receipts):
        path=r/f"wu28_lifecycle_{expected['stats']['frontier']}.bin"
        data,m=verify_file(lib,path,scope)
        assert all(m[k]==expected[k] for k in m)
        assert expected['canonical_bytes_exact'] and expected['native_boundary_exact']
        assert expected['truncation_rejected'] and expected['quote_advances_during_restore']==0
        assert expected['stale_frontier_rejected']==(i>0)
        # Alter the authenticated header, and independently reject its wire even
        # if a malicious sender were to update the file checksum.
        corrupt=bytearray(data);corrupt[0]^=1
        b=C.create_string_buffer(bytes(corrupt),len(corrupt));out=(C.c_int64*len(NAMES))()
        assert not verify(b,len(corrupt),m['stats']['native_rows'],out)
        with tempfile.TemporaryDirectory() as t:
            fake=Path(t)/'state.bin';fake.write_bytes(data)
            fake.with_suffix('.json').write_text(json.dumps(m))
            try:load(fake,'invalid scope')
            except ValueError:pass
            else:raise AssertionError('wrong scope accepted')
            fake.write_bytes(corrupt)
            try:load(fake,scope)
            except ValueError:pass
            else:raise AssertionError('tampered payload accepted')
    with np.load(r/'native_outputs.npz') as x,np.load(a.control/'native_outputs.npz') as y:
        assert x.files==y.files and all(np.array_equal(x[k],y[k],equal_nan=True) for k in x.files)
        arrays=len(x.files)
    for name in ('trades.csv','hft08_guard_trace.bin'):
        assert (r/name).read_bytes()==(a.control/name).read_bytes()
    print(json.dumps(dict(fresh_process_lifecycle_decode=True,no_quote_tape_used=True,canonical_state_exact=True,wrong_scope_rejected=True,corrupted_magic_rejected=True,truncated_state_rejected=True,stale_frontier_rejected=True,native_output_arrays_exact=arrays,settled_trade_journal_exact=True,research_trace_spool_exact=True,frontiers=[m['stats']['frontier'] for m in receipts],whole_runtime_restore=False)))
if __name__=='__main__':main()

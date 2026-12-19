"""Fresh process native and Python full owner recovery, protected output parity."""
import argparse,ctypes as C,json,gzip,tempfile
from pathlib import Path
import numpy as np
from warm_lifecycle.storage_checkpoint import verify_file,sha,bind
from warm_lifecycle.recovery_boundary import digest
from warm_lifecycle import python_owner_checkpoint as owners
p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--control',type=Path,required=True);p.add_argument('--binary',type=Path,required=True);a=p.parse_args()
r=a.run;lib=C.CDLL(str(a.binary.resolve()));scope=digest(json.loads((r/'restart_scope.json').read_text()))
checks=json.loads((r/'storage_recovery_receipt.json').read_text());assert len(checks)==2
for item in checks:
    s=item['native']['stats'];end=s['frontier'];npth=r/f'wu30_aovl_storage_{end}.gz';ppth=r/f'wu30_python_owners_{end}.gz'
    assert verify_file(lib,npth,scope)==item['native']
    m=json.loads(ppth.with_suffix('.json').read_text());assert m==item['python'] and m['scope_sha256']==scope and sha(ppth)==m['sha256'] and sha(ppth,True)==m['canonical_sha256']
    assert owners.load(ppth,end,None)==item['native_handles_rebuilt']==33
    assert item['exact'] and item['quote_advances']==0 and item['truncated_rejected'] and s['frames']>0 and s['probes']>0
    assert s['v6_committed']>0 and s['v7_committed']>0 and s['v8_committed']>0
    with tempfile.TemporaryDirectory() as t:
        bad=Path(t)/'truncated.gz'
        with ppth.open('rb') as f:bad.write_bytes(f.read(64))
        try:owners.load(bad,end,None)
        except (ValueError,EOFError,gzip.BadGzipFile):pass
        else:raise AssertionError('truncated owner accepted')
    try:owners.load(ppth,end+1,None)
    except ValueError:pass
    else:raise AssertionError('foreign frontier accepted')
    print(json.dumps(dict(frontier=end,independent_native_storage=True,independent_python_native_handles=33,native_counts=s,native_bytes=item['native']['bytes'],python_bytes=m['bytes'],elapsed_s=item['elapsed_s'])))
with np.load(r/'native_outputs.npz') as x,np.load(a.control/'native_outputs.npz') as y:
    assert x.files==y.files and all(np.array_equal(x[k],y[k],equal_nan=True) for k in x.files);num=len(x.files)
for name in ('trades.csv','hft08_guard_trace.bin'):assert (r/name).read_bytes()==(a.control/name).read_bytes()
assert checks[-1]['stale_rejected']
print(json.dumps(dict(native_arrays_exact=num,trades_exact=True,guard_trace_exact=True,two_open_position_boundaries=True,raw_tick_tape_in_checkpoint=False,whole_runtime_restore=False)))

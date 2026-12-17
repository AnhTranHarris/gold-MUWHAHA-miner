"""Only exercise changed source transport on one >250k quote prefix.
No full receiver/replay, no training. Original policies and source clocks preserved.
"""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import json,tempfile,time,numpy as np
from pathlib import Path
from ln17_25_connection import W,quotes,run,scan,map_records
from ln01_r1_connection import MODELS,R1MODELS,F,P,B
from ln34_45_connection import original_entry,forecast35
q=np.memmap(W.parent/'tl_range05_scratch/raw/month02.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')],mode='r')[:250001];t0=time.monotonic()
with tempfile.TemporaryDirectory() as td:
 root=Path(td);raw=root/'q.bin';gz=root/'q.gz';q.tofile(raw);quotes(q,gz)
 streams,pol=scan(gz);assert len(streams)==7 and all(len(v)>0 and isinstance(v,np.memmap) for v in streams.values());print('LN17–25', {k:len(v) for k,v in streams.items()},flush=True)
 x,meta=forecast35(root);a34,p34,names,stats=original_entry(root,q);assert len(a34)>0 and len(names)==len(stats) and np.isfinite(a34['x']).all()
 print('LN35–42',len(a34),len(names),flush=True)
 # A mapped native-output record must survive unlinking the named scratch path.
 small=root/'witness.bin';a34[:2].tofile(small);z=map_records(small,a34.dtype);expected=z.copy();small.unlink();assert np.array_equal(z,expected)
 receipt=dict(quote_rows=len(q),LN17_25_candidate_rows={k:len(v) for k,v in streams.items()},LN17_25_original_policies=len(pol),LN35_original_candidates=len(x[0]),LN36_42_original_candidates=len(a34),LN36_42_original_policies=len(names),fit_called=False,authority_changed=False,full_receiver_replay=False,runtime_seconds=round(time.monotonic()-t0,2))
(W/'ln_receiver_transport_boundary_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))

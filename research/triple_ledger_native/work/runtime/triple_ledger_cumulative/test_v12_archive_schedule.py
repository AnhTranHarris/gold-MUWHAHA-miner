import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
from pathlib import Path
import numpy as np,json
from v16_stream_exact import StreamingV16
from v12_full_month_inputs_archive_parity import schedule
from r66_r68_connection import QT,digest
W=Path(__file__).resolve().parent;raw=W.parent/'tl_range05_scratch/raw';r=StreamingV16();receipts=[]
for m in range(1,10):
 p=raw/f'month{m:02}.bin';pin=next(z for z in json.loads((W/'r66_r68_historical_calibration.json').read_text())['months'] if z['month']==m);assert digest(p)==pin['raw_sha256'];q=np.memmap(p,QT,'r');f,s,c,e=schedule(m,q,W.parent/'tl_gram_scratch',r);assert len(f)==len(s)==len(e)==2*len(c);assert np.array_equal(f[::2],f[1::2]);assert np.isfinite(e).all();receipts.append(dict(month=m,quotes=len(q),selected=len(c),quote_sha256=pin['raw_sha256'],fixture_used=False));print(receipts[-1],flush=True)
(W/'v12_archive_schedule_receipt.json').write_text(json.dumps(dict(status='PASS',months=receipts,fit_called=False,authority_changed=False),indent=2)+'\n')

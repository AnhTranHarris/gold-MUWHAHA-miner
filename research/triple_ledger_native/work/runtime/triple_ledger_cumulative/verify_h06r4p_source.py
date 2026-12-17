from pathlib import Path
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
from h06r4p_pretraining import W,TraceSource,P4,sha
import json,subprocess,tempfile,numpy as np
RAW=W.parent/'tl_range05_scratch/raw';CACHE=W.parent/'tl_gram_scratch';rows=[]
for m in range(1,10):
 s=TraceSource(RAW/f'month{m:02}.bin',m);n,err=s.check_frozen_scores(CACHE)
 with tempfile.TemporaryDirectory() as td:
  td=Path(td);f=s.z['f'];j=np.arange(0,len(f),max(1,len(f)//80));j=j[:len(j)//2];f[j].tofile(td/'f');limit=int(f[j[-1]])+1;subprocess.run(['/tmp/h06r4p_scan',str(s.raw),str(td/'f'),str(td/'x'),str(td/'y'),str(limit)],check=True,capture_output=True);u=np.fromfile(CACHE/f'f{m}.bin','i4');x=np.memmap(CACHE/f'x{m}.bin','f4','r').reshape(-1,140);np.testing.assert_array_equal(np.fromfile(td/'x','f4').reshape(-1,140),x[np.searchsorted(u,f[j])]);prefix=len(j)*140
 rows.append(dict(month=m,selected=len(f),union=s.union_count,fallback=s.fallback,score_coordinates=n,max_error=err,physical_prefix_coordinates=prefix,corrected_mask_rows=int(np.any(s.corrected!=s.z['masks'],axis=1).sum())));print(rows[-1],flush=True)
(W/'h06r4p_source_receipt.json').write_text(json.dumps(dict(months=rows,fit_called=False),indent=2)+'\n')

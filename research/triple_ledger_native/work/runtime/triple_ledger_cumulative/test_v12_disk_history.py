from pathlib import Path
import json, tempfile
import numpy as np
from v12_disk_history import DiskNativeHistory
from v12_native_chronological import NativeHistory
W=Path(__file__).resolve().parent;raw=W.parent/'tl_range05_scratch/raw';p=[W/'v12_native_month2_chronology.npz',W/'v12_native_month3_stream_exact.npz'];old=NativeHistory(p,raw)
with tempfile.TemporaryDirectory() as d:
 new=DiskNativeHistory(p,raw,d);checks=0
 for m,(meta,olddata) in old.months.items():
  newmeta,newdata=new.months[m];assert meta==newmeta and set(olddata)==set(newdata)
  for k,a in olddata.items():np.testing.assert_array_equal(a,newdata[k]);assert not newdata[k].flags.writeable;checks+=a.size
 t=int(np.datetime64('2026-04-01','ms').astype('i8'));jobs=0
 for b in range(3):
  for s in range(2):
   for recipient in [None,*[(r,rs) for r in range(3) if r!=b for rs in range(2)]]:
    x=old.fit_jobs(4,t,b,s,recipient,True);y=new.fit_jobs(4,t,b,s,recipient,True);assert set(x)==set(y)
    for k in x:
     assert set(x[k].arguments)==set(y[k].arguments)
     for key,v in x[k].arguments.items():np.testing.assert_array_equal(v,y[k].arguments[key]);jobs+=1
 try:new.window(4,t,4,False)
 except ValueError:pass
 else:raise AssertionError('prefix accepted in production')
 r=dict(status='PASS',coordinate_checks=checks,fit_argument_checks=jobs,fit_called=False,production_prefix_rejected=True);(W/'v12_disk_history_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(r)

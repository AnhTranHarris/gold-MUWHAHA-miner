from pathlib import Path
import json,numpy as np
from h02_reference_connection import H02Reference,SCHEDULES,VARIANTS
W=Path(__file__).resolve().parent
ref=H02Reference(W.parent/'work_route/raw/month02.bin',2)
# Compare complete archived decisions and source event prefix, with authentic quotes.
# All three source populations; both original source variants, no fitting.
n=9000;cut=4500;receipts=[]
for variant in VARIANTS:
 for schedule in SCHEDULES:
  rows=[];a=ref.replay(variant,schedule,n,rows.append);short=[];b=ref.replay(variant,schedule,cut,short.append)
  earlier=[r for r in rows if r.identity[4]<cut];assert len(earlier)==len(short)
  for x,y in zip(earlier,short):
   assert all(np.array_equal(getattr(x,k),getattr(y,k)) for k in ('identity','features','cells','forecast','actions'))
  a.update(prefix_event_checks=len(short));receipts.append(a);print(a,flush=True)
(W/'h02_source_receipt.json').write_text(json.dumps(dict(status='PASS_ORIGINAL_H02_FROZEN_SOURCE',quote_sha256=ref.quote_sha256,scenarios=receipts),indent=2)+'\n')

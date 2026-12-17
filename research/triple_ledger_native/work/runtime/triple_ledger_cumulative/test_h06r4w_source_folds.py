import json,gc
from pathlib import Path
from h06r4w_chronological_dispatch import verify_source_fold,MemoryContractSource
W=Path(__file__).resolve().parent;raw=W.parent/'tl_range05_scratch/raw';rows=[]
for m in range(2,10):
    src=MemoryContractSource(raw/f'month{m:02}.bin',m);prior=MemoryContractSource(raw/f'month{m-1:02}.bin',m-1);older=MemoryContractSource(raw/f'month{m-2:02}.bin',m-2) if m>2 else None
    row=verify_source_fold(src,prior,older);rows.append(row);print(json.dumps(row),flush=True);del src,prior,older;gc.collect()
(W/'h06r4w_source_fold_receipt.json').write_text(json.dumps(dict(status='PASS_4W_ORIGINAL_SOURCE_FOLDS',months=rows,fit_called=False,authority_changed=False),indent=2)+'\n')

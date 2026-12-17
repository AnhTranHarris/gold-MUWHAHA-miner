"""New source fold provider boundary; no model fitting or calibration execution."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import json
from r99_original_source_history import OriginalHistory,ROOT
h=OriginalHistory(ROOT.parent/'tl_range05_scratch/raw');r={}
for mode in (0,1):
    jobs=h.fold(2,mode);assert len(jobs)==6
    counts={str(k):len(v.arguments['X']) for k,v in jobs.items()};ref=h.math.history.receipts[mode][2]['sample_counts'];assert all(counts[str((s,role))]==ref[role+str(s)] for s,role in jobs)
    cal=h.calibration(3,mode);assert len(cal)==5
    r[str(mode)]={'first_fold_jobs':len(jobs),'sample_counts':counts,'calibration_bindings':list(cal)}
    print(mode,r[str(mode)],flush=True)
(ROOT/'r99_original_teacher_port_receipt.json').write_text(json.dumps(dict(status='PASS_SOURCE_TEACHER_PORT',by_mode=r,fit_called=False,calibration_called=False,authority_changed=False),indent=2)+'\n')

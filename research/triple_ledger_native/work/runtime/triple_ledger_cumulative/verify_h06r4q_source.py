import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
from h06r4q_pretraining import W, RaceSource, ORIGINS
import json
s=RaceSource(W.parent/'tl_range05_scratch/raw/month02.bin',2);r=s.full_atlas();r['original_sample_sizes']={o:len(s.sample(o)['f']) for o in ORIGINS};r['fit_called']=False
(W/'h06r4q_source_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(r,flush=True)

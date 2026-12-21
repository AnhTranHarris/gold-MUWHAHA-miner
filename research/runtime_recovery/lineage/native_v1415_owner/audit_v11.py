"""Measure frozen analog cost without fitting or changing any authority."""
from pathlib import Path
import json,sys,hashlib
import numpy as np
p=Path(sys.argv[1]).resolve()/'original_v11'
out={'family':9,'banks':[]}
sets=[]
for mode in (0,1):
 f=p/f'model_{mode}_9.npz'
 with np.load(f) as z:
  rows=z['analog_x'];s={v.tobytes() for v in rows};sets.append(s)
  out['banks'].append(dict(mode=mode,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),shape=list(rows.shape),unique_rows=len(s),sample_bytes=sum(z[k].nbytes for k in ('analog_x','analog_y','analog_norm','analog_temp'))))
out['shared_coordinate_rows']=len(sets[0]&sets[1])
out['qualification']='frozen sampled RBF training trajectories, not rolling raw market evidence; coordinate product count is algorithmic work, not measured CPU instructions or time'
out['measured_90k_queries']=3272
out['estimated_coordinate_products']=3272*896*136
print(json.dumps(out,indent=2))

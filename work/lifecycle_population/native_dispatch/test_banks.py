"""Official LightGBM FastConfig native banks on actual inherited frozen models."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import ctypes as C,sys,json
from pathlib import Path
import numpy as np,lightgbm as lgb,joblib
from lightgbm.basic import _LIB
D=Path(__file__).resolve().parent;W=D.parent.parent/'runtime/triple_ledger_cumulative'
sys.path.insert(0,str(D.parent))
from native_dispatch import _dispatch as n
addrs=tuple(C.cast(getattr(_LIB,name),C.c_void_p).value for name in ('LGBM_BoosterPredictForMatSingleRowFastInit','LGBM_BoosterPredictForMatSingleRowFast','LGBM_FastConfigFree'))
rng=np.random.default_rng(17432);groups={}
for i in (1,2,3):
 groups[f'r{i}']=[lgb.Booster(model_file=str(p)) for p in sorted((W/'original_v2/models').glob(f'r{i}_*.txt'))]
v5=joblib.load(W/'original_v5/sequence_heads.joblib');groups['v5']=[m.booster_ for m in v5.values()]
v7=joblib.load(W/'original_v7/heads.joblib');b=joblib.load(W/'original_v7/broad_heads.joblib')
for side in (0,1):
 groups[f'narrow{side}']=[m.booster_ for m in v7[f'tree{side}']]
 groups[f'broad{side}']=[m.booster_ for m in b['mods'][side]]
calls=heads=0
for name,models in groups.items():
 assert models and len({m.num_feature() for m in models})==1 and all(m.num_model_per_iteration()==1 for m in models)
 width=models[0].num_feature();ids=tuple((m._handle.value,m.best_iteration) for m in models)
 for dtype in ('f4','f8'):
  cap=n.make_bank(*addrs,width,np.dtype(dtype).num,ids)
  for i in range(16):
   x=rng.normal(0,5,(1,width)).astype(dtype)
   if i==0:x.fill(0)
   if i==1:x[0,0]=np.nan
   if i==2:x[0,-1]=np.inf
   want=np.column_stack([m.predict(x,num_threads=1) for m in models])
   got=n.predict(cap,x)
   assert got.shape==want.shape and got.dtype==want.dtype and got.tobytes()==want.tobytes(),(name,dtype,i)
   calls+=1;heads+=len(models)
   got.fill(-999)
   assert n.predict(cap,x).tobytes()==want.tobytes()
   calls+=1;heads+=len(models)
  del cap
 print('PASS',name,flush=True)
result=dict(frozen_banks=len(groups),group_comparisons=calls,head_comparisons=heads,native_stats=n.stats(),scope='standalone pinned frozen heads, generated test features including NaN and Inf; not trade replay')
(D/'bank_fixture.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))

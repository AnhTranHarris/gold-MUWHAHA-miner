"""Standalone native-vs-original prediction check on actual frozen inherited model banks."""
import json, os
os.environ['OMP_NUM_THREADS']='1';os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,joblib,lightgbm as lgb
from group_exact import Group, W, STATS
rng=np.random.default_rng(11892)
src=W/'original_v2/models'
groups={}
for r in (1,2,3):
    groups['r'+str(r)]=[lgb.Booster(model_file=str(p)) for p in sorted(src.glob(f'r{r}_*.txt'))]
v5=joblib.load(W/'original_v5/sequence_heads.joblib')
groups['v5']=[m.booster_ for m in v5.values()]
v7=joblib.load(W/'original_v7/heads.joblib');b=joblib.load(W/'original_v7/broad_heads.joblib')
for s in range(2):
    groups[f'narrow{s}']=[m.booster_ for m in v7[f'tree{s}']]
    groups[f'broad{s}']=[m.booster_ for m in b['mods'][s]]
n=0;heads=0;reuse_isolation=0
for name,models in groups.items():
    g=Group(models,name);assert g.valid
    for dtype in ('f4','f8'):
        for i in range(16):
            x=rng.normal(0,5,(1,g.nf)).astype(dtype)
            if i==0:x.fill(0)
            if i==1:x[0,0]=np.nan
            if i==2:x[0,-1]=np.inf
            ref=g.original(x);out=g(x)
            assert out.shape==ref.shape and out.dtype==ref.dtype and out.tobytes()==ref.tobytes(),(name,dtype,i)
            n+=1;heads+=len(models)
            if i in (0,1,2,15):
                out.fill(-999) # caller modification cannot modify cached prediction
                assert g(x).tobytes()==ref.tobytes()
                reuse_isolation+=1;heads+=len(models);n+=1
        x=rng.normal(size=(3,g.nf)).astype(dtype)
        assert g(x).tobytes()==g.original(x).tobytes()
        n+=1;heads+=len(models)*3
print(json.dumps(dict(group_comparisons=n,head_comparisons=heads,banks=len(groups),cache_isolation_checks=reuse_isolation,stats=dict(STATS))))

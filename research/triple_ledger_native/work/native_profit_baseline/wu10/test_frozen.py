import time,joblib,numpy as np
from pathlib import Path
from frozen_accel import Forest
W=Path(__file__).resolve().parents[2]/'runtime/triple_ledger_cumulative'
rng=np.random.default_rng(981)
n=0;ta=tb=0.
for m in range(2,10):
    models=joblib.load(W/'original_v21'/f'model{m}.joblib')
    for obj in models[2:]:
        model,tables=obj;f=Forest(obj)
        data=rng.normal(0,3,(256,model.n_features_in_)).astype('f4')
        data[::11,::13]=np.nan
        a=time.perf_counter();original=[]
        for r in data:
            out=np.zeros((1,tables[0].shape[1]),'f4')
            for t,tab in zip(model.estimators_,tables):
                out+=tab[t.apply(r[None,:])]
            original.append(out/len(tables))
        ta+=time.perf_counter()-a
        b=time.perf_counter();actual=np.concatenate([f(r[None,:]) for r in data]);tb+=time.perf_counter()-b
        np.testing.assert_array_equal(actual,np.concatenate(original))
        n+=len(data)
print('forest exact rows',n,'original sec',round(ta,4),'compiled sec',round(tb,4),'speedup',round(ta/tb,2))

import lightgbm as lgb,numpy as np,pathlib
P=pathlib.Path(__file__).parent
x=np.load(P/'fixture.npz')['hx'];p=lgb.Booster(model_file=str(P/'entry.lgb')).predict(x[:,:104]);v=np.column_stack([p]+[lgb.Booster(model_file=str(P/(m+'.lgb'))).predict(x) for m in ('hold','favorable','adverse')]);
with open(P/'fixture.bin','wb') as f:
 for a,b in zip(x,v):f.write(a.astype('<f4').tobytes());f.write(b.astype('<f8').tobytes())

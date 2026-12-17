import numpy as np,lightgbm as lgb,pandas as pd
from sklearn.metrics import roc_auc_score
D=np.dtype([('x','<f4',(58,)),('delta','<f4'),('cause','<i4'),('stage','<i4'),('group','<i4')]);a=np.concatenate([np.fromfile(f'../raw/44sample{m:02}.bin',D) for m in range(1,10)]);u=lgb.Booster(model_file='models/up.txt').predict(a['x'],num_threads=3);d=lgb.Booster(model_file='models/down.txt').predict(a['x'],num_threads=3);g=lgb.Booster(model_file='models/gain.txt').predict(a['x'],num_threads=3);r=[]
for b in (0,1):
 for pos in (0,1):
  s=(a['group']==b)&(a['x'][:,57]==pos);v=s&(a['cause']!=0);r.append(dict(block=b,positive=pos,n=int(s.sum()),resolved=int(v.sum()),resolved_direction_auc=roc_auc_score(a['cause'][v]>0,u[v]/(u[v]+d[v])),arrival_auc=roc_auc_score(a['cause'][s]!=0,np.minimum(1,u[s]+d[s])),gain_corr=np.corrcoef(g[s],a['delta'][s])[0,1],sum_over1=int(((u+d)>1)[s].sum())))
pd.DataFrame(r).to_csv('risk_decomposition.csv',index=False)

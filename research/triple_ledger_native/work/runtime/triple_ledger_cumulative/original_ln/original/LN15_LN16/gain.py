import numpy as np,pandas as pd,lightgbm as lgb
from pathlib import Path
exec(Path('fit.py').read_text().split('def cols_for')[1].split('labels=[y')[0].join(['def cols_for','']))
rows=[]
for i,n in enumerate(['direct','arrival','direction','formation','barrier']):
 m=lgb.Booster(model_file=n+'.lgb');g=m.feature_importance(importance_type='gain');
 for j,v in zip(cols[i],g):
  family='rolling' if j<64 else 'indicator' if j<176 else 'developing_candle' if j<224 else ('fib' if (j-224)%12<7 else 'grid')
  rows.append((n,int(j),family,v))
a=pd.DataFrame(rows,columns=['model','feature','family','gain']);a['fraction']=a.gain/a.groupby('model').gain.transform('sum');a.to_csv('feature_gain.csv',index=False);print(a.groupby(['model','family']).fraction.sum().unstack().round(4))

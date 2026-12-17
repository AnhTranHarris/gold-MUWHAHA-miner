import lightgbm as lgb,numpy as np,pandas as pd
neutral=np.r_[0:176,416:552];cols={'neutral':neutral,'fibonacci':np.r_[neutral,552:584],'uniform':np.r_[neutral,584:616],'event_kernel':np.r_[neutral,552:584,616:754],'kernel_only':np.arange(616,754)}
def fam(i):
 if i<64:return 'rolling_geometry'
 if i<176:return 'adaptive_filters'
 if i<496:return 'swing_grid_state'
 if i<552:return 'cross_horizon_sync'
 if i<584:return 'fibonacci_confluence'
 if i<616:return 'uniform_confluence'
 if i<712:return 'marked_event_memory'
 return 'cross_horizon_kernels'
rows=[]
for n,c in cols.items():
 m=lgb.Booster(model_file=n+'.lgb');g=m.feature_importance('gain');d=pd.DataFrame({'feature':c,'gain':g});d['family']=d.feature.map(fam);d=d.groupby('family').gain.sum();rows.extend(dict(model=n,family=k,gain=v,share=v/g.sum()) for k,v in d.items());
pd.DataFrame(rows).to_csv('feature_gain.csv',index=False);print(pd.DataFrame(rows).pivot(index='family',columns='model',values='share').round(3).fillna(0).to_string())

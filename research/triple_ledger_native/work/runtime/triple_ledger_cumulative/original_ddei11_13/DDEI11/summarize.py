from pathlib import Path
import pandas as pd
B=Path(__file__).resolve().parent.parent
for stage,months,spec in [('DDEI11',range(1,10),{'score':['config','kind','policy','lat'],'forecast':['config','kind','model','age','h','lat'],'qa':None,'cal':None}),('DDEI12',range(1,10),{'atlas':['config','age','rel','positive','provenance','lat','horizon','bar'],'entry':['config','provenance','side'],'qa':None}),('DDEI13',range(2,10),{'forecast':['config','model','age','horizon','lat','bar','positive'],'selective':['config','model','age','horizon','lat','bar','positive','cls','threshold'],'qa':None,'cal':None})]:
 D=B/stage
 for kind,keys in spec.items():
  xs=[]
  for m in months:
   try:xs.append(pd.read_csv(D/f'{kind}_{m}.csv'))
   except pd.errors.EmptyDataError:continue
  a=pd.concat(xs,ignore_index=True);a.to_csv(D/f'{kind}_all.csv',index=False)
  if keys:
   a=a.drop(columns=[c for c in ['month','side'] if c in a and c not in keys]);g=a.groupby(keys).sum(numeric_only=True).reset_index()
   if stage=='DDEI13' and kind=='forecast':g['mean_brier']=g.brier/g.n;g['mean_nll']=g.nll/g.n;g['accuracy']=g.correct/g.n
   if stage=='DDEI13' and kind=='selective':g['precision']=g.correct/g.n;g['superior_share']=g.superior/g.strict
   if stage=='DDEI11' and kind=='forecast':g['reserve_mae']=g.reserve_abs/(2*g.n);g['tail_brier']=g.tail_sq/(8*g.n);g['race_brier']=g.race_sq/(8*g.n)
   g.to_csv(D/f'{kind}_summary.csv',index=False)

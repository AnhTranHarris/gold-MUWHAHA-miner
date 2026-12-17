import pandas as pd
from pathlib import Path
D=Path(__file__).resolve().parent;a=pd.read_csv(D.parent/'early_exit_baseline/period_loss_clustering.csv');x=a[(a.scope=='full')&(a.clock=='original_exit_sec')&(a.period=='day')].copy();x=x[x.label.str[:7].isin(['2026-03','2026-04'])];x['week']=(pd.to_datetime(x.label)-pd.to_timedelta(pd.to_datetime(x.label).dt.weekday,unit='d')).dt.strftime('%Y-%m-%d');x['month']=x.label.str[:7];parts=[]
for key,col in [('day','label'),('week','week'),('month','month')]:
 y=x.groupby(col)[['trades','wins','losses','gross_win','gross_loss','net']].sum().reset_index().rename(columns={col:'key'});y['avg_win']=y.gross_win/y.wins;y['avg_loss']=y.gross_loss/y.losses;y['net_per_trade']=y.net/y.trades;y['period']=key;parts.append(y)
s=pd.concat(parts,ignore_index=True);g=pd.read_csv(D/'period_economics.csv').merge(s,on=['period','key'],suffixes=('','_source'),how='inner');metrics=['gross_win','gross_loss','net','avg_win','avg_loss','net_per_trade'];assert set(g.period)=={'day','week','month'}
for k in metrics:g[k+'_pass']=g[k]>=g[k+'_source']
g['all_six_pass']=g[[k+'_pass' for k in metrics]].all(axis=1);g.to_csv(D/'source_grading.csv',index=False);g.groupby(['policy','latency','period'])[[k+'_pass' for k in metrics]+['all_six_pass']].sum().reset_index().to_csv(D/'grade_counts.csv',index=False)
print('grade rows',len(g));print(g[(g.period=='month')&(g.latency==0)][['key','policy','gross_loss','gross_loss_source','all_six_pass']].to_string(index=False))

from pathlib import Path
import pandas as pd
D=Path(__file__).resolve().parent
for p in ['', 'prob_']:
 x=pd.concat([pd.read_csv(D/f'{p}month_{m}.csv') for m in range(1,10)]);x.to_csv(D/f'{p}monthly.csv',index=False)
 for label,xx in [('all',x),('jun_sep',x[x.month>=6])]:
  y=xx.groupby(['config','policy','side']).sum(numeric_only=True).drop(columns='month').reset_index();y['win_pct']=100*y.wins/y.n;y['net']=y.net_cents/100;y['unknown']=y.n-y.known;y['mean_hold_sec']=y.hold_ms/y.known/1000;y.to_csv(D/f'{p}{label}.csv',index=False)
x=pd.concat([pd.read_csv(D/f'calibration_{m}.csv') for m in range(2,10)]);x.to_csv(D/'calibration_monthly.csv',index=False);y=x.groupby(['head','event']).sum(numeric_only=True).reset_index();y['brier']=y.brier_sum/y['count'];y['base_brier']=y.base_brier_sum/y['count'];y['relative_improvement_pct']=100*(y.base_brier-y.brier)/y.base_brier;y['forecast_rate']=y.pred_sum/y['count'];y['observed_rate']=y.event_sum/y['count'];y.to_csv(D/'calibration_all.csv',index=False)
pd.concat([pd.read_csv(D/f'qa_{m}.csv') for m in range(1,10)]).to_csv(D/'qa_all.csv',index=False)

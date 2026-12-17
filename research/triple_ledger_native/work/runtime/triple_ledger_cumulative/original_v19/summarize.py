import pandas as pd
from pathlib import Path
O=Path(__file__).resolve().parent
for prefix in ('','paired_'):
 d=pd.concat([pd.read_csv(O/f'{prefix}monthly_{m}.csv') for m in range(1,10)],ignore_index=True)
 d.to_csv(O/f'{prefix}monthly.csv',index=False)
 for suffix,sub in [('all',d),('monthly_jun_sep',d[d.month>=6])]:
  s=sub.groupby(['schedule','model']).sum(numeric_only=True);s['accuracy']=100*s.wins/s.trades;s['net']=s.net_cents/100;s['exacc']=100*s.exclusive_correct/s.exclusive;s.reset_index().to_csv(O/f'{prefix}{suffix}.csv',index=False)

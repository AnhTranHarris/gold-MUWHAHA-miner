from pathlib import Path
import pandas as pd
O=Path(__file__).resolve().parent
for prefix in ('','renewal_'):
 m=pd.concat([pd.read_csv(O/f'{prefix}monthly_{k}.csv') for k in range(1,10)],ignore_index=True);m.to_csv(O/f'{prefix}monthly.csv',index=False)
 for name,d in [('all',m),('jun_sep',m[m.month>=6])]:
  a=d.groupby(['schedule','model']).sum(numeric_only=True).reset_index();a['accuracy']=100*a.wins/a.trades;a['net']=a.net_cents/100;a.to_csv(O/f'{prefix}{name}.csv',index=False)
for prefix,start in [('duration',1),('forecast',2),('renewal_forecast',2)]:pd.concat([pd.read_csv(O/f'{prefix}_{m}.csv') for m in range(start,10)]).to_csv(O/f'{prefix}_all.csv',index=False)
for name,keys in [('stress',['workflow','schedule','model','cost']),('attribution',['schedule','model','destination'])]:
 d=pd.concat([pd.read_csv(O/f'{name}_{m}.csv') for m in range(1,10)]).groupby(keys).sum(numeric_only=True).reset_index()
 if name=='stress':d['accuracy']=100*d.wins/d.trades;d['net']=d.net_cents/100
 d.to_csv(O/f'{name}_all.csv',index=False)

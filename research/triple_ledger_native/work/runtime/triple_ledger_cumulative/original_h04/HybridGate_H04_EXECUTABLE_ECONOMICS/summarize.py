from pathlib import Path
import pandas as pd
D=Path(__file__).resolve().parent
for key,group in [('month',['config','policy','side']),('liquidity',['config','latency_ms']),('micro_month',['config','policy','side']),('friction',['config','side'])]:
 x=pd.concat([pd.read_csv(D/f'{key}_{m}.csv') for m in range(1,10)],ignore_index=True);y=x.groupby(group).sum(numeric_only=True).drop(columns='month').reset_index();x.to_csv(D/f'{key}_monthly.csv',index=False);y.to_csv(D/f'{key}_all.csv',index=False)

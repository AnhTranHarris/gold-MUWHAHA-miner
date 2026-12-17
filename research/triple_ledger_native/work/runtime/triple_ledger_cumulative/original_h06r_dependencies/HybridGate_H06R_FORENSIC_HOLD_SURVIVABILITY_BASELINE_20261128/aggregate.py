from pathlib import Path
import pandas as pd
D=Path(__file__).resolve().parent
for k,group in [('paths',['config','side','cohort']),('landmarks',['config','age_s','side','state','cohort']),('context',['config','state','candle_vote','spread_change','adverse1']),('policy',['config','cycle','policy','latency']),('censor',['config','reason']),('exit_order',['config','side','outcome'])]:
 a=pd.concat([pd.read_csv(D/f'{k}_{m}.csv') for m in range(1,10)],ignore_index=True);a.to_csv(D/f'{k}_monthly.csv',index=False);a.drop(columns='month').groupby(group,as_index=False).sum(numeric_only=True).to_csv(D/f'{k}_summary.csv',index=False)

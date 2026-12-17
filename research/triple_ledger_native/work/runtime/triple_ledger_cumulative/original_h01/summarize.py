from pathlib import Path
import pandas as pd, numpy as np, json
D=Path(__file__).resolve().parent;F=D.parent/'HybridGate_ENTRY_FREEZE_V21_20261128'
for pref in ['', 'selective_']:
 x=pd.concat([pd.read_csv(D/f'{pref}monthly_{m}.csv') for m in range(1,10)],ignore_index=True);x.to_csv(D/f'{pref}monthly.csv',index=False);a=x.groupby(['config','policy','side']).sum(numeric_only=True).reset_index().drop(columns=['month']);a['net']=a.net_cents/100;a['acc']=100*a.wins/a.n;a['mean_hold']=a.hold_ms_sum/a.known/1000;a.to_csv(D/f'{pref}all.csv',index=False)
for n in ['grid','comparison','draw','verify']:
 x=pd.concat([pd.read_csv(D/f'{n}_{m}.csv') for m in range(1,10)],ignore_index=True);x.to_csv(D/f'{n}_all.csv',index=False)
d=pd.read_csv(D/'draw_all.csv');rows=[]
for (w,k),a in d.groupby(['workflow','policy']):
 v=0;high=0;maxdd=0
 for _,r in a.sort_values('month').iterrows():maxdd=max(maxdd,r.max_closed_drawdown,high-(v+r.min_prefix));high=max(high,v+r.max_prefix);v+=r.net
 rows.append(dict(workflow=w,policy=k,net_cents=int(v),max_closed_drawdown_cents=int(maxdd),extra20_net_cents=int(a.extra20_net.sum()),extra20_wins=int(a.extra20_wins.sum())))
pd.DataFrame(rows).to_csv(D/'closed_drawdown_summary.csv',index=False)
x=pd.read_csv(D/'monthly.csv');e=pd.read_csv(F/'expected_30s.csv');checks=[]
for _,r in x[(x.policy=='timer28')&(x.side=='ALL')].iterrows():
 a=e[(e.month==r.month)&(e.model==r.config)].iloc[0];assert all(int(r[k])==int(a[l]) for k,l in [('n','trades'),('strict','strict'),('oracle_wins','wins'),('oracle_net_cents','net_cents')]);checks.append(dict(month=r.month,config=r.config,n=int(r.n),strict=int(r.strict),oracle_wins=int(r.oracle_wins),oracle_net_cents=int(r.oracle_net_cents),matches=4))
pd.DataFrame(checks).to_csv(D/'entry_oracle_reconciliation.csv',index=False);print('oracle reconciled',len(checks)*4)

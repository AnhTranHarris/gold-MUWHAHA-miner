import pandas as pd, numpy as np
from pathlib import Path
D=Path(__file__).resolve().parent;R=D.parent;S=Path('/tmp/whatif_models/HFT_LEDGER_ECONOMIC_BENCHMARK')
cols=['scheduled','closed','wins','losses','gross_win','gross_loss','net','late','early']
pol=['control','parent_budget','expected','robust','capital_dual','residual','residual_dual']
cash=pd.concat([pd.read_csv(p) for p in sorted(D.glob('cash_*.csv'))],ignore_index=True);cash.to_csv(D/'all_cash_scenarios.csv',index=False)
fresh=pd.concat([pd.read_csv(p) for p in sorted(D.glob('fresh_[0-9][0-9]_*.csv'))],ignore_index=True);fresh.to_csv(D/'all_fresh_accounts.csv',index=False)
print('cash scenarios',len(cash),'fresh',len(fresh))
raw=pd.concat([pd.read_csv(p) for p in sorted(D.glob('daily_*.csv'))],ignore_index=True);raw=raw[raw.policy.isin(pol)].copy()
j=pd.read_csv(R/'whatif_v3/daily_raw.csv');j=j[(j.policy=='hft07_hft09')&(j.cohort=='all_schedule')&(j.basis=='observed_fills')&j.day.str.startswith('2026-01')].copy();j['closed']=j.resolved;j['early']=0;j['month']=1
for k in ['gross_win','gross_loss','net']:j[k]/=100
for p in pol:raw=pd.concat([raw,j[['day','month','latency']+cols].assign(policy=p)],ignore_index=True)
assert not raw.duplicated(['policy','latency','day']).any(),raw[raw.duplicated(['policy','latency','day'])]
raw.to_csv(D/'full_daily.csv',index=False)
raw['week']=(pd.to_datetime(raw.day)-pd.to_timedelta(pd.to_datetime(raw.day).dt.weekday,unit='D')).dt.strftime('%Y-%m-%d');raw['month']=raw.day.str[:7];raw['all']='Jan-Sep source rows'
res=[];grades=[]
for scope in ['all','month','week','day']:
 a=raw.groupby(['policy','latency',scope])[cols].sum().reset_index().rename(columns={scope:'key'});a['period']=scope;a['avg_win']=a.gross_win/a.wins;a['avg_loss']=a.gross_loss/a.losses;a['net_per_trade']=a.net/a.closed;a['win_rate']=100*a.wins/a.closed;a['profit_factor']=a.gross_win/-a.gross_loss;res.append(a)
 b=pd.read_csv(S/f'mapped_full_{scope}.csv');print(scope,b.columns.tolist()[:3]);key=scope if scope in b.columns else 'period' if 'period' in b.columns else None
 if scope=='all':b['key']='Jan-Sep source rows'
 else:b['key']=b[key].astype(str)
 a=a.merge(b[['key','gross_winning_usd','gross_losing_usd','net_usd','avg_win_usd','avg_loss_usd','net_per_trade_usd']],on='key',how='outer',validate='many_to_one',indicator=True);assert (a._merge=='both').all(),a[a._merge!='both'];a=a.drop(columns='_merge')
 for name,x,y in [('gross_win_pass','gross_win','gross_winning_usd'),('gross_loss_pass','gross_loss','gross_losing_usd'),('net_pass','net','net_usd'),('avg_win_pass','avg_win','avg_win_usd'),('avg_loss_pass','avg_loss','avg_loss_usd'),('expectancy_pass','net_per_trade','net_per_trade_usd')]:a[name]=a[x]+1e-8>=a[y]
 a['all_six_pass']=a.filter(regex='_pass$').all(axis=1);grades.append(a)
res=pd.concat(res,ignore_index=True);grades=pd.concat(grades,ignore_index=True);res.to_csv(D/'period_economics.csv',index=False);grades.to_csv(D/'source_grading.csv',index=False);g=grades.groupby(['policy','latency','period']).agg(n=('key','size'),**{k:(k,'sum') for k in grades.filter(regex='_pass$')}).reset_index();g.to_csv(D/'grading_counts.csv',index=False)
print(res[res.period=='all'].to_string(index=False));print(g[(g.latency==0)&g.policy.isin(['control','parent_budget','residual','residual_dual'])].to_string(index=False));print(res[(res.period=='month')&(res.latency==0)&res.policy.isin(['control','parent_budget','residual'])][['policy','key','net','gross_loss','avg_win','avg_loss','net_per_trade','late']].to_string(index=False))
F=fresh;fs=F.groupby(['policy','latency','period']).agg(n=('key','size'),net_sum=('net','sum'),negative=('net',lambda s:(s<0).sum()),no_trade=('closed',lambda s:(s==0).sum()),min_equity=('min_equity','min'),margin_reject=('margin_reject','sum'),late=('late','sum'),stopout=('stopout','sum'),worst_dd=('max_dd_pct','max')).reset_index();fs.to_csv(D/'fresh_summary.csv',index=False);print(fs.to_string(index=False));print('fresh months',F.month.unique())

from pathlib import Path
import pandas as pd,numpy as np
D=Path(__file__).resolve().parent;P=D.parent/'plerci_capital'
policies=['control','utility','cash_guard','pooled_access','adaptive_cash_guard'];x=pd.concat([pd.read_csv(p) for n in policies for p in sorted(D.glob(n+'_*.csv'))],ignore_index=True);x.to_csv(D/'all_new_scenarios.csv',index=False)
b=pd.read_csv(P/'all_fresh_accounts.csv').query('policy=="admission" and month>=4').copy(); b['policy']='PLERCI12';b['cliff_actions']=0
z=pd.concat([b,x.query('policy!="control"')],ignore_index=True);z['profitable']=z.net>0;z['negative']=z.net<0;z['no_trade']=z.closed==0
s=z.groupby(['policy','period','latency']).agg(n=('net','size'),positive=('profitable','sum'),negative=('negative','sum'),no_trade=('no_trade','sum'),min_equity=('min_equity','min'),net=('net','sum'),gross_win=('gross_win','sum'),gross_loss=('gross_loss','sum'),closed=('closed','sum'),late=('late','sum'),stopout=('stopout','sum'),actions=('cliff_actions','sum')).reset_index();s.to_csv(D/'matched_summary.csv',index=False)
keys=['month','period','key','latency'];v=x.query('policy!="control"').merge(b[keys+['net','min_equity','gross_loss','gross_win','closed','late']],on=keys,suffixes=('','_base'),validate='many_to_one');v['delta_net']=v.net-v.net_base;v['rescued']=(v.net_base<0)&(v.net>=0);v['new_failure']=(v.net_base>=0)&(v.net<0);v['persisting_failure']=(v.net_base<0)&(v.net<0);v.to_csv(D/'paired_accounts.csv',index=False)
v[(v.period=='day')&(v.rescued|v.new_failure|v.persisting_failure)].to_csv(D/'failure_transitions.csv',index=False)
# Reuse exact date-matched target columns already established in PLERCI-12.
t=pd.read_csv(P/'source_grading.csv').query('policy=="admission"')[keys+['target_trades','target_gross_win','target_gross_loss','target_net','target_avg_win','target_avg_loss','target_net_per_trade']];assert not t.duplicated(keys).any()
g=z.merge(t,on=keys,validate='many_to_one');g['net_per_trade']=g.net/g.closed.replace(0,np.nan);valid=(g.closed>0)&(g.target_trades>0)
for a in ['gross_win','gross_loss','net','avg_win','avg_loss','net_per_trade']:
 g[a+'_pass']=valid&(g[a]>=g['target_'+a])
g['avg_win_pass']&=g.wins>0;g['avg_loss_pass']&=g.losses>0
cols=[a+'_pass' for a in ['gross_win','gross_loss','net','avg_win','avg_loss','net_per_trade']];g['all_six_pass']=g[cols].all(axis=1);cols+=['all_six_pass'];g.to_csv(D/'source_grading.csv',index=False);gc=g.groupby(['policy','period','latency']).agg(n=('key','size'),**{k:(k,'sum') for k in cols}).reset_index();gc.to_csv(D/'grading_counts.csv',index=False)
print('SCOPE',len(x),int(x.closed.sum()),'new controller runs',len(x.query('policy!="control"')))
print(s.query('period=="day"').to_string(index=False));print(v.groupby(['policy','period'])[['rescued','new_failure','persisting_failure','delta_net']].sum().to_string());print('nominal grading');print(gc.query('latency==0').to_string(index=False));print('failure transitions cash guard');print(v.query('policy=="cash_guard" and period=="day" and (rescued or new_failure or persisting_failure)')[['key','latency','net_base','net','rescued','new_failure']].to_string(index=False))

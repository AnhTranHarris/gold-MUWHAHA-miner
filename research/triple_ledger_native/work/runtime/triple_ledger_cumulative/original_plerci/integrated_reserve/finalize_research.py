from pathlib import Path
import pandas as pd,numpy as np, hashlib
D=Path(__file__).resolve().parent
x=pd.concat([pd.read_csv(D/f'integrated_{m:02}.csv') for m in (3,4)],ignore_index=True);keys=['month','period','key','latency'];assert len(x)==1100 and not x.duplicated(keys+['kind']).any();b=x[x.kind=='control'].set_index(keys);assert len(b)==220
for c in ['net','gross_loss','late','min_equity']:
 x['delta_'+c]=x[c]-x.set_index(keys).index.map(b[c])
summary=x.groupby(['period','kind']).agg(n=('net','size'),net=('net','sum'),loss=('gross_loss','sum'),net_delta=('delta_net','sum'),loss_delta=('delta_gross_loss','sum'),negative=('net',lambda z:(z<0).sum()),no_fill=('closed',lambda z:(z==0).sum()),minimum_equity=('min_equity','min'),late=('late','sum'),late_delta=('delta_late','sum'),new_release=('new_release','sum'),new_veto=('new_veto','sum'),changed_receipts=('changed_receipts','sum'),closed=('closed','sum'),stopout=('stopout','sum')).reset_index();summary.to_csv(D/'integrated_summary.csv',index=False)
cols=['month','period','key'];t=[]
for f,m in [('plerci_capital/source_grading.csv',3),('plerci_release/source_grading.csv',4)]:
 a=pd.read_csv(D/f);a=a[a.month==m];targets=[c for c in a if c.startswith('target_')];a=a[cols+targets].drop_duplicates();assert not a.duplicated(cols).any();t.append(a)
g=x.merge(pd.concat(t),on=cols,validate='many_to_one');assert len(g)==len(x)
g['net_per_trade']=g.net/g.closed.replace(0,np.nan)
for c in ['gross_win','gross_loss','net','avg_win','avg_loss','net_per_trade']:
 g[c+'_pass']=(g[c]>=g['target_'+c]-1e-9)&(g.closed>0)
g['all_six_pass']=g[[c+'_pass' for c in ['gross_win','gross_loss','net','avg_win','avg_loss','net_per_trade']]].all(axis=1)
g.to_csv(D/'source_grading.csv',index=False);gr=g[g.latency==0].groupby(['period','kind'])[[c for c in g if c.endswith('_pass')]].sum().reset_index();gr.to_csv(D/'source_grading_counts.csv',index=False);print(gr.to_string(index=False));print(summary.to_string(index=False));print(x[(x.period=='day')&(x.net<0)][['month','key','latency','kind','net','min_equity']].to_string(index=False))

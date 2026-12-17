from pathlib import Path
import numpy as np,pandas as pd
D=Path(__file__).resolve().parent
x=pd.concat([pd.read_csv(p) for p in sorted(D.glob('fresh_*.csv'))],ignore_index=True);x.to_csv(D/'all_fresh_accounts.csv',index=False)
b=pd.read_csv(D.parent/'plerci_seq/all_fresh_accounts.csv').query('policy=="chain_route"');assert len(b)==772
x=x[x.policy!='control'];y=pd.concat([b,x],ignore_index=True);y['risk_reject']=y['risk_reject'].fillna(0);y['net_per_trade']=y.net/y.closed.replace(0,np.nan);y['profitable']=y.net>0;y['negative']=y.net<0;y['no_trade']=y.closed==0
summary=y.groupby(['policy','period','latency']).agg(n=('net','size'),negative=('negative','sum'),positive=('profitable','sum'),no_trade=('no_trade','sum'),min_equity=('min_equity','min'),worst_dd=('max_dd_pct','max'),sum_net=('net','sum'),sum_gross_profit=('gross_win','sum'),sum_gross_loss=('gross_loss','sum'),closed=('closed','sum'),margin_reject=('margin_reject','sum'),risk_reject=('risk_reject','sum'),late=('late','sum'),stopout=('stopout','sum')).reset_index();summary.to_csv(D/'fresh_summary.csv',index=False)
# Date-matched source economic target. Original source day grouping is source exit date, not new entry date.
s=pd.read_csv(D.parent/'whatif_v3/benchmark_comparison.csv').query('policy=="hft07_hft09" and latency==0 and cohort=="all_schedule" and basis=="observed_fills" and scope=="mapped_full" and period=="day"').copy();assert s.key.is_unique;s['date']=pd.to_datetime(s.key);s['month']=s.date.dt.month;s['week']=s.date.dt.to_period('W-SUN');cols=['trades','wins_source','losses_source','gross_winning_usd','gross_losing_usd','net_usd'];records=[]
for r in y.itertuples(index=False):
 t=pd.Timestamp(r.key);src=s[s.date==t] if r.period=='day' else s[s.month==t.month] if r.period=='month' else s[(s.month==t.month)&(s.week==t.to_period('W-SUN'))];d=src[cols].sum();nt=int(d.trades);tw=d.gross_winning_usd/max(1,d.wins_source);tl=d.gross_losing_usd/max(1,d.losses_source);tn=d.net_usd/max(1,nt)
 d0=dict(r._asdict(),target_trades=nt,target_gross_win=d.gross_winning_usd,target_gross_loss=d.gross_losing_usd,target_net=d.net_usd,target_avg_win=tw,target_avg_loss=tl,target_net_per_trade=tn)
 # No trade does not certify a meaningful economic pass.
 g=[r.gross_win>=d.gross_winning_usd,r.gross_loss>=d.gross_losing_usd,r.net>=d.net_usd,r.wins>0 and r.avg_win>=tw,r.losses>0 and r.avg_loss>=tl,r.closed>0 and r.net_per_trade>=tn]
 d0.update(dict(zip(['gross_win_pass','gross_loss_pass','net_pass','avg_win_pass','avg_loss_pass','expectancy_pass'],[bool(z and nt>0 and r.closed>0) for z in g])));d0['all_six_pass']=bool(all(g) and nt>0 and r.closed>0);records.append(d0)
gr=pd.DataFrame(records);gr.to_csv(D/'source_grading.csv',index=False);gc=gr.groupby(['policy','period','latency']).agg(n=('key','size'),**{k:(k,'sum') for k in ['gross_win_pass','gross_loss_pass','net_pass','avg_win_pass','avg_loss_pass','expectancy_pass','all_six_pass']}).reset_index();gc.to_csv(D/'grading_counts.csv',index=False)
print('MATCHED GRADES 0ms');print(gc.query('latency==0 and policy in ["admission","chain_route","opportunity","wait"]').to_string(index=False));print('NEW',len(x)+88,'fresh tests');print(summary.query('policy=="admission"').to_string(index=False))

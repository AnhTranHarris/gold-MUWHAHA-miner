from pathlib import Path
import pandas as pd,numpy as np
D=Path(__file__).resolve().parent;E=D.parent/'plerci_episode';C=D.parent/'plerci_capital';rows=[]
for p in sorted(D.glob('atlas_*.csv')):
 a=pd.read_csv(p);b=a[(a.active==1)&(a.resolved==1)];base=b[(b.a0==0)&(b.a1==0)]
 rows.append(dict(file=p.name,contexts=a[['start','latency']].drop_duplicates().shape[0],no_proposal=int((a.active==0).sum()),unresolved=int((a.resolved==0).sum()),actual_proposal_contexts=len(base),distinct_parent_trades=base.first_id.nunique(),branches=len(b),fills=b.closed.sum(),prefix_checks=b.prefix_checks.sum()))
pd.DataFrame(rows).to_csv(D/'atlas_summary.csv',index=False)
# Compare second action only on the same realized first branch and same second proposal.
rows=[]
for p in sorted(D.glob('atlas_*300000_1.csv')):
 a=pd.read_csv(p);a=a[(a.resolved==1)&(a.active==1)];b=a[(a.a1==0)&(a.second==1)].set_index(['start','latency','a0']);
 for (a0,a1),s in a[a.a1>0].groupby(['a0','a1']):
  s=s.set_index(['start','latency','a0']);q=b.loc[s.index];d=s.net-q.net;rows.append(dict(file=p.name,first_action=int(a0),second_action=int(a1),matched=len(s),cash_base=q.net.sum(),cash_new=s.net.sum(),delta_net=d.sum(),gross_loss_delta=(s.gross_loss-q.gross_loss).sum(),negative_base=q.negative.sum(),negative_new=s.negative.sum(),access_base=q.access.sum(),access_new=s.access.sum(),late_base=q.late.sum(),late_new=s.late.sum(),better=(d>0).sum(),worse=(d<0).sum(),min_eq_base=q.min_equity.min(),min_eq_new=s.min_equity.min()))
pd.DataFrame(rows).to_csv(D/'second_action_paired.csv',index=False)
x=pd.concat([pd.read_csv(D/'forward_short_routes.csv'),pd.read_csv(D/'adaptive_short_routes.csv')],ignore_index=True);b=x[x.kind=='control'].set_index(['start','latency']);rr=[]
for k,v in x.groupby('kind'):
 v=v.set_index(['start','latency']);z=b.loc[v.index];rr.append(dict(kind=k,n=len(v),net=v.net.sum(),delta_net=(v.net-z.net).sum(),gross_loss=v.gross_loss.sum(),gross_loss_delta=(v.gross_loss-z.gross_loss).sum(),negative=v.negative.sum(),rescued=((z.negative>0)&(v.negative==0)).sum(),new_failure=((z.negative==0)&(v.negative>0)).sum(),late=v.late.sum(),minimum_equity=v.min_equity.min(),access=v.access.sum(),restored=v.restored.sum(),actions=(v.action>0).sum()))
pd.DataFrame(rr).to_csv(D/'short_summary.csv',index=False)
base=pd.read_csv(E/'full_05_6.csv').query("period=='day'").copy();base['kind']='latch';base['first_action']=0;base['second_action']=0;base['net_base']=base.net;base['equity_base']=base.min_equity;base['late_base']=base.late;d=pd.concat([base]+[pd.read_csv(p) for p in sorted(D.glob('daily_05*.csv'))],ignore_index=True);d.to_csv(D/'daily_all.csv',index=False);rows=[]
for (k,l),g in d.groupby(['kind','latency']):rows.append(dict(kind=k,latency=l,n=len(g),net=g.net.sum(),delta_net=(g.net-g.net_base).sum(),gross_win=g.gross_win.sum(),gross_loss=g.gross_loss.sum(),negative=(g.net<0).sum(),no_trade=(g.closed==0).sum(),min_equity=g.min_equity.min(),stopout=g.stopout.sum(),late=g.late.sum(),late_delta=(g.late-g.late_base).sum(),first_actions=(g.first_action>0).sum(),second_actions=(g.second_action>0).sum(),closed=g.closed.sum()))
pd.DataFrame(rows).to_csv(D/'daily_summary_by_latency.csv',index=False)
rows=[]
for k,g in d.groupby('kind'):rows.append(dict(kind=k,n=len(g),net=g.net.sum(),delta_net=(g.net-g.net_base).sum(),gross_loss=g.gross_loss.sum(),negative=(g.net<0).sum(),no_trade=(g.closed==0).sum(),min_equity=g.min_equity.min(),stopout=g.stopout.sum(),late=g.late.sum(),late_delta=(g.late-g.late_base).sum(),first_actions=(g.first_action>0).sum(),second_actions=(g.second_action>0).sum(),closed=g.closed.sum()))
pd.DataFrame(rows).to_csv(D/'daily_summary.csv',index=False)
# Reuse original exact source period targets from the parent grading table. No new source mapping.
t=pd.read_csv(E/'source_grading.csv');cols=[c for c in t if c.startswith('target_')];t=t[(t.month==5)&(t.period=='day')][['key']+cols].drop_duplicates();assert len(t)==21;d=d[d.latency==0].merge(t,on='key',validate='many_to_one');d['net_per_trade']=d.net/d.closed.replace(0,np.nan)
for k in ['gross_win','gross_loss','net','avg_win','avg_loss','net_per_trade']:d[k+'_pass']=d[k]>=d['target_'+k]-1e-9
ps=[k+'_pass' for k in ['gross_win','gross_loss','net','avg_win','avg_loss','net_per_trade']];d['all_six_pass']=d[ps].all(axis=1);d[['key','kind','closed']+cols+ps+['all_six_pass']].to_csv(D/'source_grading.csv',index=False);d.groupby('kind')[ps+['all_six_pass']].sum().reset_index().to_csv(D/'grading_counts.csv',index=False)
# Exact unresolved failure lineage: no proposal in two April failures; March no fitted specialist.
a=pd.read_csv(E/'failure_transitions.csv');a=a[(a.policy=='latch')&(a.net<0)][['key','latency','net','cliff_actions','net_base','min_equity']].copy();a['reason']=np.where(a.cliff_actions>0,'incorrect accepted proposal; requires prior evidence','no accepted proposal; veto-only controller cannot act');p=pd.read_csv(C/'all_fresh_accounts.csv');p=p[(p.month==3)&(p.period=='day')&(p.policy=='admission')&(p.net<0)][['key','latency','net','min_equity']].copy();p['reason']='March: no earlier-month cliff head; unchanged';a=pd.concat([p,a],ignore_index=True);a.to_csv(D/'remaining_failure_scope.csv',index=False)
print(pd.read_csv(D/'atlas_summary.csv').to_string(index=False));print(pd.read_csv(D/'short_summary.csv').to_string(index=False));print(pd.read_csv(D/'daily_summary.csv').to_string(index=False));print(pd.read_csv(D/'grading_counts.csv').to_string(index=False));print(pd.read_csv(D/'second_action_paired.csv').query("file=='atlas_04_dense_active_300000_1.csv'").to_string(index=False))

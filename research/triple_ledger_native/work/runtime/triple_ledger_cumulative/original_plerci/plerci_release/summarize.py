from pathlib import Path
import pandas as pd,numpy as np,zipfile
D=Path(__file__).resolve().parent
# Source ledger reconstructed from original archive, not model outputs.
archive=D.parent/'R9_FEB_SEP_COINEXX_244372_OUTCOME_ALIGNED_MERGE_V1_20261122.zip';source=[]
with zipfile.ZipFile(archive) as z:
 for m in range(2,10):
  names=[n for n in z.namelist() if n.startswith(f'months/2026-{m:02}/')]
  def read(tag,cols):
   n=next(n for n in names if tag in n and n.endswith('.csv'));return pd.read_csv(z.open(n),usecols=cols)
  a=read('INDEPENDENT_OUTCOME_ORACLE',['original_row','entry_quote_ordinal','exit_quote_ordinal','entry_time_msc','exit_time_msc','aligned_net_usd','side']);p=read('ORACLE_INTRATRADE_PATH_METRICS',['original_row','entry_quote_ordinal','exit_quote_ordinal','max_observed_quote_gap_milliseconds']);f=read('ORACLE_STUDY_FLAGS',['original_row','overlaps_any_other_mapped_trade','borrowed_time_outside_nonoverlap_partition']);a=a.merge(p,on=['original_row','entry_quote_ordinal','exit_quote_ordinal'],validate='one_to_one').merge(f,on='original_row',validate='one_to_one');a=a[(a.exit_time_msc-a.entry_time_msc<30000)&(a.exit_quote_ordinal>a.entry_quote_ordinal+1)&(a.max_observed_quote_gap_milliseconds<=2000)&(a.overlaps_any_other_mapped_trade==0)&(a.borrowed_time_outside_nonoverlap_partition==0)].copy();a['month']=m;a['day']=pd.to_datetime(a.exit_time_msc,unit='ms').dt.strftime('%Y-%m-%d');source.append(a)
s=pd.concat(source,ignore_index=True);assert len(s)==154689
rows=[]
for m,a in s.groupby('month'):
 c=[]
 for _,day in a.groupby('day'):
  v=day.sort_values(['exit_time_msc','exit_quote_ordinal']).aligned_net_usd.to_numpy();
  if len(v)>=3:c.append(np.lib.stride_tricks.sliding_window_view(v,3))
 chain=np.concatenate(c);adverse=np.maximum(0,-np.cumsum(chain,axis=1).min(axis=1))
 for r in [0,.25,.5,1,2,5]:rows.append(dict(month=m,reserve=r,paths=len(a),complete_three_closure_windows=len(chain),one_closure_deficit_count=int((a.aligned_net_usd<-r).sum()),three_closure_deficit_count=int((adverse>r+1e-9).sum()),one_closure_deficit_rate=float((a.aligned_net_usd<-r).mean()),three_closure_deficit_rate=float((adverse>r+1e-9).mean()),max_three_closure_deficit=float(adverse.max())))
pd.DataFrame(rows).to_csv(D/'source_reserve_envelope.csv',index=False)
# Research branches have overlapping starts and parent trades. Do not sum their cash as system returns.
rows=[]
for m in [3,4,5]:
 for h,fn,cn in [(120,f'branches_{m:02}_60.csv',f'contexts_{m:02}_60.csv'),(300,f'wide_branches_{m:02}.csv',f'wide_contexts_{m:02}.csv')]:
  a=pd.read_csv(D/fn);c=pd.read_csv(D/cn);assert 'error' not in c or c.error.isna().all();assert not a.duplicated(['start','latency','ord','act']).any();assert (a.maturity>=a.ms).all()
  for act,g in a.groupby('act'):
   d=dict(month=m,horizon_seconds=h,action=int(act),start_stress_contexts=len(c),branches=len(g),distinct_parent_trades=g.first_id.nunique(),mean_net_delta=g.d_net.mean(),mean_gross_loss_delta=g.d_gross_loss.mean(),mean_min_equity_delta=g.d_min_equity.mean(),negative_episode_delta=int(g.d_negative.sum()),access_improvement=int((g.d_access>0).sum()),access_harm=int((g.d_access<0).sum()),deadline_delta=int(g.d_late.sum()),prefix_receipts=int(g.prefix.sum()))
   if h==300:d.update(base_parent_cliff=int(g.base_parent_cliff.sum()),alt_parent_cliff=int(g.alt_parent_cliff.sum()),cliff_rescue=int(((g.base_parent_cliff==1)&(g.alt_parent_cliff==0)).sum()),cliff_harm=int(((g.base_parent_cliff==0)&(g.alt_parent_cliff==1)).sum()),base_chain_cliff=int(g.base_chain_cliff.sum()),alt_chain_cliff=int(g.alt_chain_cliff.sum()))
   rows.append(d)
pd.DataFrame(rows).to_csv(D/'branch_summary.csv',index=False)
# Full simulations: separate daily, weekly, monthly independent starting accounts.
files=sorted(D.glob('daily_*.csv'))+sorted(D.glob('capdaily_*.csv'))+sorted(D.glob('extended_*.csv'));a=[]
for p in files:
 t=pd.read_csv(p);t['file']=p.name;t['period']=t.period if 'period'in t else 'day';t['policy']=t.kind if 'kind'in t else 'cooperative';a.append(t)
allruns=pd.concat(a,ignore_index=True);allruns.to_csv(D/'all_runs.csv',index=False);rows=[]
for (m,pol,period),g in allruns.groupby(['month','policy','period']):
 rows.append(dict(month=m,policy=pol,period=period,n=len(g),base_net=g.base_net.sum(),net=g.net.sum(),net_delta=(g.net-g.base_net).sum(),gross_loss_delta=(g.gross_loss-g.base_loss).sum(),base_negative=int((g.base_net<0).sum()),negative=int((g.net<0).sum()),rescues=int(((g.base_net<0)&(g.net>=0)).sum()),new_failures=int(((g.base_net>=0)&(g.net<0)).sum()),base_min_equity=g.base_equity.min(),min_equity=g.min_equity.min(),late_delta=int((g.late-g.base_late).sum()),release=int(g.release_count.sum()),veto=int(g.veto_count.sum()),stopout=int(g.stopout.sum()),base_closed=int(g.base_closed.sum()),closed=int(g.closed.sum())))
pd.DataFrame(rows).to_csv(D/'full_run_summary.csv',index=False)
co=allruns[allruns.policy=='cooperative'].copy();assert len(co)==660 and not co.duplicated(['period','key','latency']).any();co.to_csv(D/'cooperative_accounts.csv',index=False)
# Reuse original source economic targets already derived and pinned by previous stage. Compare same calendar windows.
old=pd.read_csv(D.parent/'plerci_episode'/'source_grading.csv');old=old[old.policy=='latch'];keys=['month','period','key','latency'];cols=['target_trades','target_gross_win','target_gross_loss','target_net','target_avg_win','target_avg_loss','target_net_per_trade'];g=co.merge(old[keys+cols],on=keys,validate='one_to_one');assert len(g)==len(co);g['net_per_trade']=g.net/g.closed.replace(0,np.nan)
for col,targ in [('gross_win','target_gross_win'),('gross_loss','target_gross_loss'),('net','target_net'),('avg_win','target_avg_win'),('avg_loss','target_avg_loss'),('net_per_trade','target_net_per_trade')]:g[col+'_pass']=g[col]>=g[targ]-1e-8
passes=[x+'_pass' for x in ['gross_win','gross_loss','net','avg_win','avg_loss','net_per_trade']];g['all_six_pass']=g[passes].all(axis=1);g.to_csv(D/'source_grading.csv',index=False);g.groupby(['period','latency'])[passes+['all_six_pass']].sum().reset_index().to_csv(D/'source_grading_counts.csv',index=False)
print('source',len(s),'contexts',sum(len(pd.read_csv(x)) for x in list(D.glob('contexts_*.csv'))+list(D.glob('wide_contexts_*.csv'))),'runs',len(allruns),'cooperative',len(co));print(pd.DataFrame(rows).to_string(index=False));print('COOP',co.groupby('period').agg(n=('net','size'),net=('net','sum'),base_net=('base_net','sum'),loss=('gross_loss','sum'),base_loss=('base_loss','sum'),min_eq=('min_equity','min'),base_eq=('base_equity','min'),late=('late','sum'),base_late=('base_late','sum'),release=('release_count','sum'),veto=('veto_count','sum'),stopouts=('stopout','sum'),closed=('closed','sum'),base_closed=('base_closed','sum')));print('source grades nominal',g[g.latency==0].groupby('period')[passes+['all_six_pass']].sum());print('base grades nominal',old[old.latency==0].groupby('period')[passes+['all_six_pass']].sum());print('negative daily',co[co.period=='day'].groupby('latency').agg(base_negative=('base_net',lambda v:(v<0).sum()),negative=('net',lambda v:(v<0).sum()),min_eq=('min_equity','min'),base_eq=('base_equity','min'),no_trade=('closed',lambda v:(v==0).sum())))

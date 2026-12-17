import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import pathlib,pandas as pd,numpy as np,json,hashlib,zipfile
D=pathlib.Path(__file__).resolve().parent;B=D.parent;BEN=B/'HFT_LEDGER_ECONOMIC_BENCHMARK';families={'direction':D,'online':D/'online','joint_menu':D/'menu'}
full=pd.read_csv(BEN/'mapped_full_month.csv');strict=pd.read_csv(BEN/'mapped_strict_under30_month.csv');targets=pd.DataFrame({'month':np.arange(1,10),'calendar_month':full.month,'full_min_net_usd':full.net_usd,'full_max_losing_cash_usd':-full.gross_losing_usd,'strict_min_net_usd':strict.net_usd,'strict_max_losing_cash_usd':-strict.gross_losing_usd,'full_avg_win_usd':full.avg_win_usd,'full_avg_loss_usd':full.avg_loss_usd,'full_net_per_trade_usd':full.net_per_trade_usd,'strict_avg_win_usd':strict.avg_win_usd,'strict_avg_loss_usd':strict.avg_loss_usd,'strict_net_per_trade_usd':strict.net_per_trade_usd});targets.to_csv(D/'mandatory_monthly_targets.csv',index=False)
allrows=[];periods=[];receipts=[];sides=[]
for family,folder in families.items():
 for m in range(1,10):
  a=pd.read_csv(folder/f'score_{m}.csv');p=pd.read_csv(folder/f'period_{m}.csv.gz');side=pd.read_csv(folder/f'side_{m}.csv');sides.append(side.assign(family=family));
  for grain in ['month','week','day','hour']:
   g=p[p.grain==grain].groupby(['model','lat'])[['cash','gain','loss','win','loser','p5','known']].sum().sort_index();x=a.set_index(['model','lat']).sort_index();np.testing.assert_array_equal(g.values,x[['net','gross_win','gross_loss','wins','losses','p5','known']].values)
  allrows.append(a.assign(family=family));periods.append(p.assign(family=family));receipts.append(dict(family=family,month=m,policies=a.model.nunique(),checks=len(a)*4*7,score_sha256=hashlib.sha256((folder/f'score_{m}.csv').read_bytes()).hexdigest(),decision_sha256=hashlib.sha256((folder/f'decisions_{m}.npz').read_bytes()).hexdigest()))
a=pd.concat(allrows,ignore_index=True);a.to_csv(D/'all_scores.csv',index=False);pd.concat(sides).to_csv(D/'monthly_by_side.csv',index=False);pd.DataFrame(receipts).to_csv(D/'receipts.csv',index=False)
# USD values are normalized to 0.01 lot. Unknown fills never contribute cash and never count as compliant.
ma=a.merge(targets,on='month');ma['net_usd']=ma.net/100;ma['losing_cash_usd']=-ma.gross_loss/100;ma['avg_win_usd']=ma.gross_win/100/ma.wins.replace(0,np.nan);ma['avg_loss_usd']=ma.gross_loss/100/ma.losses.replace(0,np.nan);ma['net_per_resolved_trade_usd']=ma.net/100/ma.known;ma['win_rate_pct']=100*ma.wins/ma.known;ma['profit_factor']=ma.gross_win/(-ma.gross_loss).replace(0,np.nan)
for prefix in ['full','strict']:
 ma[prefix+'_profit_gap_usd']=ma[prefix+'_min_net_usd']-ma.net_usd;ma[prefix+'_loss_excess_usd']=ma.losing_cash_usd-ma[prefix+'_max_losing_cash_usd'];ma[prefix+'_profit_pass']=ma[prefix+'_profit_gap_usd']<=0;ma[prefix+'_loss_pass']=ma[prefix+'_loss_excess_usd']<=0;ma[prefix+'_joint_pass']=ma[prefix+'_profit_pass']&ma[prefix+'_loss_pass'];ma[prefix+'_complete_pass']=ma[prefix+'_joint_pass']&(ma.unknown==0)&(ma.late==0)
ma.to_csv(D/'monthly_target_grading.csv',index=False,float_format='%.6f')
cols=['entries','known','unknown','late','wins','losses','zero','gross_win','gross_loss','net','p5','p7','flips','paired','converted','damaged','tail_gain','tail_loss','full_profit_pass','full_loss_pass','full_joint_pass','strict_profit_pass','strict_loss_pass','strict_joint_pass']
s=ma.groupby(['family','model','lat'])[cols].sum().reset_index();s['net_usd']=s.net/100;s['gross_win_usd']=s.gross_win/100;s['gross_loss_usd']=s.gross_loss/100;s['avg_win_usd']=s.gross_win/100/s.wins;s['avg_loss_usd']=s.gross_loss/100/s.losses;s['net_per_trade_usd']=s.net/100/s.known;s['win_rate_pct']=100*s.wins/s.known;s['profit_factor']=s.gross_win/(-s.gross_loss);s.to_csv(D/'economic_summary.csv',index=False,float_format='%.6f')
p=pd.concat(periods,ignore_index=True);p=p.groupby(['family','model','lat','grain','ts'])[['cash','gain','loss','win','loser','p5','known']].sum().reset_index();p['avg_win_usd']=p.gain/100/p.win.replace(0,np.nan);p['avg_loss_usd']=p.loss/100/p.loser.replace(0,np.nan);p['net_per_trade_usd']=p.cash/100/p.known;p['positive']=p.cash>0
# Source buckets retained separately. Join on calendar bucket rather than dropping no-trade periods.
for scope in ['mapped_full','mapped_strict_under30']:
 chunks=[]
 for grain in ['month','week','day','hour']:
  x=pd.read_csv(BEN/f'{scope}_{grain}.csv');print(scope,grain,x.columns[:3].tolist());key=x.columns[1];dt=pd.to_datetime(x[key]);x['ts']=dt.astype(str).str[:19];x['grain']=grain;chunks.append(x[['ts','grain','net_usd','gross_winning_usd','gross_losing_usd','trades','avg_win_usd','avg_loss_usd','net_per_trade_usd']].rename(columns={k:scope+'_'+k for k in ['net_usd','gross_winning_usd','gross_losing_usd','trades','avg_win_usd','avg_loss_usd','net_per_trade_usd']}))
 pd.concat(chunks,ignore_index=True).to_csv(D/f'{scope}_period_targets.csv',index=False)
ps=p.groupby(['family','model','lat','grain']).agg(active_periods=('positive','size'),profitable_periods=('positive','sum'),net_cents=('cash','sum'),winning_cash_cents=('gain','sum'),losing_cash_cents=('loss','sum'),known=('known','sum')).reset_index();ps.to_csv(D/'period_summary.csv',index=False)
# No need to duplicate complete period tables: monthly files are already retained in archive.
o=pd.concat([pd.read_csv(D/f'oracle_{m}.csv') for m in range(1,10)]);o=o.merge(targets,on='month');o['menu_oracle_net_usd']=o.menu_oracle_net/100;o['menu_oracle_loss_magnitude_usd']=-o.menu_oracle_loss/100;o['full_joint_ceiling_pass']=(o.menu_oracle_net_usd>=o.full_min_net_usd)&(o.menu_oracle_loss_magnitude_usd<=o.full_max_losing_cash_usd);o.to_csv(D/'oracle_monthly.csv',index=False)
print('receipts',len(receipts),'period reconciliation checks',sum(x['checks'] for x in receipts),'score rows',len(a),'policy path delay comparisons',a.entries.sum(),'unknown',a.unknown.sum(),'late',a.late.sum())
print('all full joint passes',ma.full_joint_pass.sum(),'strict joint passes',ma.strict_joint_pass.sum())
print(s[(s.lat==0)&s.model.isin(['strict','timer','full3_ledger_tail','ledger_tail_hybrid','menu3_cash','menu3_preserve','menu3_conversion'])][['family','model','net_usd','gross_loss_usd','avg_win_usd','avg_loss_usd','win_rate_pct','p5','known','unknown']].to_string(index=False))
print(ps[(ps.lat==0)&ps.model.isin(['strict','ledger_tail_hybrid','menu3_cash'])][['family','model','grain','profitable_periods','active_periods']].to_string(index=False))

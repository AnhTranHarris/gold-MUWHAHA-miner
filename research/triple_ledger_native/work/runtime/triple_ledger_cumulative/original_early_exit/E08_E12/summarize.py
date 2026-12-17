from pathlib import Path
import numpy as np,pandas as pd
D=Path(__file__).resolve().parent;R=D.parent;V=R/'whatif_v3';cols=['closed','wins','losses','gross_win','gross_loss','net','late'];policies=['control','grid','joint','fib','pressure','dual_pressure'];full=pd.concat([pd.read_csv(D/f'full_{m:02}.csv') for m in (3,4,5)],ignore_index=True);daily=pd.concat([pd.read_csv(D/f'daily_{m:02}.csv') for m in (3,4,5)],ignore_index=True)
# June full cash receipts completed before fresh account timeout: every compressed difference is empty.
v=np.load(V/'execution_06.npz');dates=pd.to_datetime(v['fill_ms'],unit='ms').strftime('%Y-%m-%d');june=[];jd=[]
for name in policies:
 for lat in (0,250,1000):
  dif=np.load(D/f'diff_06_{name}_{lat}.npz');assert len(dif['i'])==len(dif['o'])==0;o=v[f'hft07_hft09_{lat}'];cash=o[:,5];r=dict(month=6,policy=name,latency=lat,scheduled=len(o),closed=int(o[:,14].sum()),wins=int((cash>0).sum()),losses=int((cash<0).sum()),gross_win=np.maximum(cash,0).sum()/100,gross_loss=np.minimum(cash,0).sum()/100,net=cash.sum()/100,early=0,late=int(o[:,7].sum()),win_to_nonpositive=0,loss_to_win=0,loss_reduced=0,five_plus_lost=0,five_plus_gained=0);june.append(r);jd.append(pd.DataFrame(dict(day=dates,closed=o[:,14],wins=cash>0,losses=cash<0,gross_win=np.maximum(cash,0)/100,gross_loss=np.minimum(cash,0)/100,net=cash/100,late=o[:,7])).groupby('day').sum().reset_index().assign(month=6,policy=name,latency=lat))
raw=pd.concat([full,pd.DataFrame(june)],ignore_index=True);rd=pd.concat([daily,*jd],ignore_index=True);pd.DataFrame(june).to_csv(D/'june_cash_receipt_reconstruction.csv',index=False)
cal=pd.concat([pd.read_csv(p) for p in sorted(D.glob('calrun_*.csv'))],ignore_index=True);cd=pd.concat([pd.read_csv(p) for p in sorted(D.glob('calday_*.csv'))],ignore_index=True);cc=raw[(raw.policy=='control')&(raw.month>=4)];ccd=rd[(rd.policy=='control')&(rd.month>=4)];cal=pd.concat([cc,cal],ignore_index=True);cd=pd.concat([ccd,cd],ignore_index=True)
raw.to_csv(D/'monthly_cash.csv',index=False);cal.to_csv(D/'calibrated_monthly_cash.csv',index=False)
metrics=['scheduled','closed','wins','losses','gross_win','gross_loss','net','early','late','win_to_nonpositive','loss_to_win','loss_reduced','five_plus_lost','five_plus_gained']
for name,fr in [('raw',raw),('calibrated',cal)]:
 g=fr.groupby(['policy','latency'])[metrics].sum().reset_index();g['avg_win']=g.gross_win/g.wins;g['avg_loss']=g.gross_loss/g.losses;g['net_per_trade']=g.net/g.closed;b=g[g.policy=='control'].set_index('latency');g['net_delta']=g.net-g.latency.map(b.net);g['gross_loss_improvement']=g.gross_loss-g.latency.map(b.gross_loss);g.to_csv(D/f'{name}_summary.csv',index=False);print(name,g[['policy','latency','net','net_delta','gross_loss_improvement','early','late','scheduled']].round(2).to_string(index=False))
# Separate source economic grade populations; preserve source-clock vs scheduled-entry grouping convention.
source=pd.read_csv(R/'early_exit_baseline/period_loss_clustering.csv');source=source[(source.scope=='full')&(source.clock=='original_exit_sec')&(source.period=='day')].copy();source['day']=source.label;allgrades=[];allperiods=[]
for name,df,ms in [('raw',rd,[3,4,5,6]),('calibrated',cd,[4,5,6])]:
 def per(z,col):
  z=z.copy();z['week']=(pd.to_datetime(z.day)-pd.to_timedelta(pd.to_datetime(z.day).dt.weekday,unit='d')).dt.strftime('%Y-%m-%d');z['month']=z.day.str[:7];return z
 df=per(df,'day');s=per(source[source.day.str[5:7].astype(int).isin(ms)],'day');periods=[];grades=[]
 for k in ['month','week','day']:
  y=df.groupby([k,'policy','latency'])[cols].sum().reset_index().rename(columns={k:'key'});y['avg_win']=y.gross_win/y.wins.replace(0,np.nan);y['avg_loss']=y.gross_loss/y.losses.replace(0,np.nan);y['net_per_trade']=y.net/y.closed.replace(0,np.nan);y['period']=k;y['experiment']=name;periods.append(y)
  t=s.groupby(k)[['trades','wins','losses','gross_win','gross_loss','net']].sum().reset_index().rename(columns={k:'key'});t['avg_win']=t.gross_win/t.wins.replace(0,np.nan);t['avg_loss']=t.gross_loss/t.losses.replace(0,np.nan);t['net_per_trade']=t.net/t.trades;g=y.merge(t,on='key',suffixes=('','_source'));met=['gross_win','gross_loss','net','avg_win','avg_loss','net_per_trade'];
  for v0 in met:g[v0+'_pass']=g[v0]>=g[v0+'_source']
  g['all_six_pass']=g[[v0+'_pass' for v0 in met]].all(axis=1);grades.append(g)
 allperiods.extend(periods);allgrades.extend(grades)
pd.concat(allperiods).to_csv(D/'period_economics.csv',index=False);g=pd.concat(allgrades);g.to_csv(D/'source_grading.csv',index=False);g.groupby(['experiment','policy','latency','period'])[[k+'_pass' for k in ['gross_win','gross_loss','net','avg_win','avg_loss','net_per_trade']]+['all_six_pass']].sum().reset_index().to_csv(D/'grade_counts.csv',index=False)
fresh=pd.concat([pd.read_csv(D/f'fresh_{m:02}.csv') for m in (3,4,5)],ignore_index=True);fc=pd.concat([pd.read_csv(p) for p in sorted(D.glob('calfresh_*.csv'))],ignore_index=True);fc0=fresh[(fresh.policy=='control')&(fresh.latency==0)&(fresh.month>=4)].copy();# no June fresh raw control saved; compare calibrated Apr-May only in matched fresh report; June candidate-only retain raw.
for name,df in [('raw',fresh),('calibrated_matched',pd.concat([fc0,fc[fc.month<6]])),('calibrated_all',fc)]:
 df=df.copy();df['negative']=df.net<0;df['no_fill']=df.closed==0;df['experiment']=name;df.to_csv(D/f'{name}_fresh_accounts.csv',index=False);u=df.groupby(['period','policy','latency']).agg(cohorts=('net','size'),negative=('negative','sum'),no_fill=('no_fill','sum'),net=('net','sum'),gross_loss=('gross_loss','sum'),min_equity=('min_equity','min'),stopout=('stopout','sum'),early=('early','sum')).reset_index();u.to_csv(D/f'{name}_fresh_summary.csv',index=False);print(name,'fresh',len(df));print(u.query('period=="day" and latency==0').round(2).to_string(index=False))
pd.concat([pd.read_csv(D/f'cal_{m:02}.csv') for m in (3,4,5,6)]).to_csv(D/'forecast_calibration.csv',index=False);pd.concat([pd.read_csv(D/f'recal_{m:02}.csv') for m in (4,5,6)]).to_csv(D/'forward_recalibration.csv',index=False)

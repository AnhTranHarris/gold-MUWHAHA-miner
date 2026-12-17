import pandas as pd,numpy as np
from pathlib import Path
p=Path(__file__).resolve().parent
d=pd.concat([pd.read_csv(x).assign(month=int(x.stem[-2:])) for x in sorted(p.glob('tape_[0-9][0-9].csv'))]);assert len(d)==270;d.to_csv(p/'tape_monthly.csv',index=False);s=d.groupby(['type','horizon']).sum(numeric_only=True);s['next_follow_cond']=s.follow/s.next_changed;s['next_follow_all']=s.follow/s.fillable;s['post_dir_cond']=s.postup/(s.postup+s.postdown);s['post_mid_mean']=s.postmid/s.postn;s['net_mean']=s.net/s.postn;s['pre_fill_mid_mean']=s.nextmid/s.fillable;s.to_csv(p/'tape_summary.csv');assert s.xs(1,level='horizon').n.sum()==71794732
x=pd.read_csv(p/'directional_grade.csv')
# Keep weighting within each evaluated month; no pooled AUC across recalibrated fold scores.
g=pd.DataFrame([dict(model=name,n=int(q.n.sum()),weighted_month_auc=np.average(q.auc,weights=q.n)) for name,q in x.groupby('model')]);g.to_csv(p/'directional_summary.csv',index=False)
a=pd.read_csv(p/'portfolio_monthly.csv');g=a.groupby('policy').agg({'net':'sum','completed':'sum','flips':'sum','proposals':'sum','deadline_failures':'sum','booked_dd':'max','wins':'sum'});g['net_per_trade']=g.net/g.completed;g.to_csv(p/'portfolio_summary.csv')
b=pd.read_csv(p/'path_monthly.csv');h=b.groupby('policy').sum(numeric_only=True).drop(columns=['fold','month']);h['mean_gross']=h.sum_gross/h.n;h['deep_loss_pct']=h.loss200/h.n*100;h['profit_capture']=h.sum_capture/h.sum_oracle_positive;h['loss_regret']=h.sum_loss_regret/h.oracle_nonpositive;h['mean_hold']=h.sum_age/h.n/1000;h.to_csv(p/'path_summary.csv')

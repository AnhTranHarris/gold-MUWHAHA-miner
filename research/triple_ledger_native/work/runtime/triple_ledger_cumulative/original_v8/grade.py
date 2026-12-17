"""Primary all nine months oracle grade; delayed fills are separate stress diagnostics."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,pandas as pd
from pathlib import Path
from fit import R,U,T,P,O
names=['parent','R25_joint','R25_conservative','R26_raw','R27_dual','R28_adaptive','R28_cash','R29_expert_reliable','R29_expert_cash','R30_robust','R30_robust_cash'];records=[];stress=[];pair=[];forensics=[];coverage=[]
for mode in (0,1):
 root=P/'broad_run' if mode else P
 for m in range(1,10):
  a=np.fromfile(P/f'input{m}.bin',R);p=np.fromfile(root/f'm{m}_R19_tree.bin',U);j=np.flatnonzero(p['side']>=0);s0=p['side'][j];valid=a['valid'][j]>0;y=a['y'][j];v0=y[np.arange(len(j)),s0];alt=y[np.arange(len(j)),1-s0];d=np.fromfile(T/f'm{m}.stress','i4').reshape(-1,3,3)[j];x=np.memmap(T/f'm{m}.feat','f4','r').reshape(-1,72);assert len(x)==len(a)
  for side in (0,1):
   for label,cond in [('rescue',(v0<=0)&(alt>0)),('damage',(v0>0)&(alt<=0)),('better_both',(v0>0)&(alt>v0)),('retain_both',(v0>0)&(alt>0)&(v0>=alt)),('neither',(v0<=0)&(alt<=0))]:
    mask=(s0==side)&valid&cond;z=x[j[mask]]
    if len(z):forensics.append(dict(schedule=mode,month=m,side=side,cohort=label,n=len(z),**{f'f{k}':v for k,v in enumerate(z.mean(0))}))
  for name in names:
   o=p if name=='parent' else np.fromfile(T/f'r{mode}/m{m}_{name}.bin',U);assert len(o)==len(a) and np.array_equal(o['side']>=0,p['side']>=0);s=o['side'][j];assert np.isin(s,[0,1]).all();v=y[np.arange(len(j)),s];known=v[valid];exclusive=valid&(np.sum(y>0,axis=1)==1);rec=dict(schedule=mode,month=m,model=name,trades=len(j),strict=int(valid.sum()),unknown=int((~valid).sum()),wins=int((known>0).sum()),losses=int((known<0).sum()),breakeven=int((known==0).sum()),gross_profit_cents=int(known[known>0].sum(dtype='i8')),gross_loss_cents=int(known[known<0].sum(dtype='i8')),net_cents=int(known.sum(dtype='i8')),regret_cents=int((y.max(1)[valid]-known).sum(dtype='i8')),exclusive=int(exclusive.sum()),correct=int((exclusive&(v>0)).sum()),active_days=len(np.unique(a['t'][j]//86400000)))
   for side,lab in [(0,'buy'),(1,'sell')]:
    k=s==side;rec[lab+'_trades']=int(k.sum());rec[lab+'_wins']=int((k&valid&(v>0)).sum());rec[lab+'_net_cents']=int(v[k&valid].sum(dtype='i8'))
   records.append(rec);pair.append(dict(schedule=mode,month=m,model=name,switched=int((s!=s0).sum()),rescued=int((valid&(v0<=0)&(v>0)).sum()),damaged=int((valid&(v0>0)&(v<=0)).sum()),net_delta_cents=int((v[valid]-v0[valid]).sum(dtype='i8'))))
   for k,delay in enumerate([100,250,500]):
    vv=d[:,k,0]>0;w=d[np.arange(len(j)),k,1+s];common=valid&vv
    stress.append(dict(schedule=mode,month=m,model=name,delay_ms=delay,trades=len(j),strict=int(vv.sum()),wins=int((vv&(w>0)).sum()),net_cents=int(w[vv].sum(dtype='i8')),common=int(common.sum()),common_base_wins=int((common&(v>0)).sum()),common_delayed_wins=int((common&(w>0)).sum()),common_base_net_cents=int(v[common].sum(dtype='i8')),common_delayed_net_cents=int(w[common].sum(dtype='i8'))))
   # Extra symmetric fill/exit slippage stress (not a fill simulator): total 5/10/20 cents/trade.
   for cost in [5,10,20]:
    stress.append(dict(schedule=mode,month=m,model=name,delay_ms=-cost,trades=len(j),strict=int(valid.sum()),wins=int((valid&(v>cost)).sum()),net_cents=int((v[valid]-cost).sum(dtype='i8')),common=int(valid.sum()),common_base_wins=int((valid&(v>0)).sum()),common_delayed_wins=int((valid&(v>cost)).sum()),common_base_net_cents=int(v[valid].sum(dtype='i8')),common_delayed_net_cents=int((v[valid]-cost).sum(dtype='i8'))))
  print('graded',mode,m,flush=True)
df=pd.DataFrame(records);df.to_csv(O/'monthly.csv',index=False);pd.DataFrame(pair).to_csv(O/'paired.csv',index=False);pd.DataFrame(forensics).to_csv(O/'geometry_forensics.csv',index=False)
for label,mask in [('all',df.month>=1),('jan',df.month==1),('feb_sep',df.month>=2),('jun_sep',df.month>=6)]:
 d=df[mask].groupby(['schedule','model']).sum(numeric_only=True).drop(columns='month').reset_index();d['accuracy']=d.wins/d.trades;d['pf']=d.gross_profit_cents/-d.gross_loss_cents;d['net_per_trade']=d.net_cents/100/d.trades;d['trades_per_day']=d.trades/d.active_days;d['exclusive_accuracy']=d.correct/d.exclusive;d.to_csv(O/f'{label}.csv',index=False);print(label,d[['schedule','model','trades','accuracy','net_cents']].to_string(index=False),flush=True)
s=pd.DataFrame(stress);s.to_csv(O/'stress_monthly.csv',index=False);s=s.groupby(['schedule','model','delay_ms']).sum(numeric_only=True).drop(columns='month').reset_index();s['accuracy']=s.wins/s.trades;s['common_base_accuracy']=s.common_base_wins/s.common;s['common_delayed_accuracy']=s.common_delayed_wins/s.common;s.to_csv(O/'stress_all.csv',index=False)

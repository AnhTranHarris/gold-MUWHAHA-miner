from fit import *
rows=[];stress=[]
for mode in (0,1):
 root=P/'broad_run' if mode else P
 for m in range(1,10):
  a=np.fromfile(P/f'input{m}.bin',R);p=np.fromfile(root/f'm{m}_R19_tree.bin',U);d=np.fromfile(T/f'm{m}.stress','i4').reshape(-1,3,3)
  for name in ['parent','R31_rank_parent','R31_rank_joint']:
   o=p if name=='parent' else np.fromfile(T/f'r{mode}/m{m}_{name}.bin',U);i=np.flatnonzero(o['side']>=0);s=o['side'][i];assert np.isin(s,[0,1]).all();g=a['valid'][i]>0;y=a['y'][i];v=y[np.arange(len(i)),s];w=v[g];ex=g&(np.sum(y>0,axis=1)==1);r=dict(schedule=mode,month=m,model=name,trades=len(i),strict=int(g.sum()),unknown=int((~g).sum()),wins=int((w>0).sum()),losses=int((w<0).sum()),breakeven=int((w==0).sum()),gross_profit_cents=int(w[w>0].sum(dtype='i8')),gross_loss_cents=int(w[w<0].sum(dtype='i8')),net_cents=int(w.sum(dtype='i8')),regret_cents=int((y.max(1)[g]-w).sum(dtype='i8')),exclusive=int(ex.sum()),correct=int((ex&(v>0)).sum()),active_days=len(np.unique(a['t'][i]//86400000)),shared=int((p['side'][i]>=0).sum()),new=int((p['side'][i]<0).sum()),removed=int(((p['side']>=0)&(o['side']<0)).sum()))
   for side,lab in [(0,'buy'),(1,'sell')]:
    k=s==side;r[lab+'_trades']=int(k.sum());r[lab+'_wins']=int((k&g&(v>0)).sum());r[lab+'_net_cents']=int(v[k&g].sum(dtype='i8'))
   rows.append(r)
   for k,delay in enumerate([100,250,500]):
    good=d[i,k,0]>0;q=d[i,k,1+s];stress.append(dict(schedule=mode,month=m,model=name,scenario=delay,trades=len(i),strict=int(good.sum()),wins=int((good&(q>0)).sum()),net_cents=int(q[good].sum(dtype='i8'))))
   for cost in [5,10,20]:stress.append(dict(schedule=mode,month=m,model=name,scenario=-cost,trades=len(i),strict=int(g.sum()),wins=int((g&(v>cost)).sum()),net_cents=int((v[g]-cost).sum(dtype='i8'))))
  print('opportunity graded',mode,m,flush=True)
x=pd.DataFrame(rows);x.to_csv(O/'opportunity_monthly.csv',index=False)
for label,mask in [('all',x.month>=1),('feb_sep',x.month>=2),('jun_sep',x.month>=6)]:
 z=x[mask].groupby(['schedule','model']).sum(numeric_only=True).drop(columns='month').reset_index();z['accuracy']=z.wins/z.trades;z['net_per_trade']=z.net_cents/100/z.trades;z['pf']=z.gross_profit_cents/-z.gross_loss_cents;z['trades_per_day']=z.trades/z.active_days;z['exclusive_accuracy']=z.correct/z.exclusive;z.to_csv(O/f'opportunity_{label}.csv',index=False);print(label,z[['schedule','model','trades','accuracy','net_cents','new','removed']].to_string(index=False))
z=pd.DataFrame(stress);z.to_csv(O/'opportunity_stress_monthly.csv',index=False);z=z.groupby(['schedule','model','scenario']).sum(numeric_only=True).drop(columns='month').reset_index();z['accuracy']=z.wins/z.trades;z.to_csv(O/'opportunity_stress_all.csv',index=False)

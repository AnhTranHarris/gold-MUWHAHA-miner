import numpy as np,pandas as pd,json,hashlib
from pathlib import Path
O=Path(__file__).parent;T=Path('/tmp/aovl6');P=Path('/tmp/aovl5');R=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('sel','<i4'),('base_side','<i4'),('group','<i4',(5,)),('p','<f4',(12,)),('y','<i4',(2,))],align=True); U=np.dtype([('side','<i4'),('score','<f4'),('actual','<f4'),('virt','<f4')]); models=['v4','Actual_static','Dual_static','Actual_memory','Dual_context','Dual_multiscale','Dual_disagreement','Dual_dynamic','Dual_broad','Stream_gradient','Stream_experts','Stream_joint','Stream_dynamic','Stream_broad','Side_authority','Side_dynamic']; rows=[];paired=[]; forensics=[]
def data(m):return np.fromfile(T/f'input{m}.bin',R)
def out(m,k):return np.fromfile(T/f'm{m}_{k}.bin',U)
for m in range(1,10):
 a=data(m);z=np.load(P/f'pred{m}.npz');base=out(m,'v4');assert np.array_equal(a['sel']>0,base['side']>=0);assert np.array_equal(a['base_side'][a['sel']>0],base['side'][a['sel']>0]);
 for k in models:
  o=out(m,k);s=o['side']; i=np.flatnonzero(s>=0);g=a['valid'][i]>0; y=a['y'][i];v=y[np.arange(len(i)),s[i]];p=v[g];ex=((y>0).sum(1)==1)&g;both=((y>0).sum(1)==2)&g;best=y.max(1);x=dict(month=m,model=k,trades=len(i),strict=int(g.sum()),unknown=int((~g).sum()),wins=int((p>0).sum()),losses=int((p<0).sum()),breakeven=int((p==0).sum()),gross_profit_cents=int(p[p>0].sum(dtype='int64')),gross_loss_cents=int(p[p<0].sum(dtype='int64')),net_cents=int(p.sum(dtype='int64')),regret_cents=int((best[g]-p).sum(dtype='int64')),exclusive=int(ex.sum()),correct=int((ex&(v>0)).sum()),both=int(both.sum()),perfect_positive=int(((best>0)&g).sum()),perfect_unique=int(((best>0)&g&(y[:,0]!=y[:,1])).sum()),active_days=len(np.unique(a['t'][i]//86400000)),positive15=int(((z['y'][i,s[i],0]>0)&z['v'][i,0]).sum()),late_positive=int(((z['y'][i,s[i],2]>0)&g).sum()))
  for j,name in enumerate(['buy','sell']):
   ss=s[i]==j;mask=g&ss;x[name+'_trades']=int(ss.sum());x[name+'_wins']=int((mask&(v>0)).sum());x[name+'_net_cents']=int(v[mask].sum(dtype='int64'))
  rows.append(x)
  if np.array_equal(s>=0,base['side']>=0):
   b=y[np.arange(len(i)),base['side'][i]];p0=dict(month=m,model=k,switched=int((s[i]!=base['side'][i]).sum()),rescued=int((g&(b<=0)&(v>0)).sum()),damaged=int((g&(b>0)&(v<=0)).sum()),net_delta_cents=int((v[g]-b[g]).sum(dtype='int64')));paired.append(p0)
  if k in ['v4','Dual_disagreement','Dual_dynamic']:
   for j in range(2):
    for gr in np.unique(a['group'][i,1]):
     u=(a['group'][i,1]==gr)&g&(s[i]==j);forensics.append(dict(month=m,model=k,side=j,context=int(gr),n=int(u.sum()),wins=int((u&(v>0)).sum()),net_cents=int(v[u].sum(dtype='int64')),regret_cents=int((best[u]-v[u]).sum(dtype='int64'))))
 print('graded',m,flush=True)
q=pd.DataFrame(rows);q.to_csv(O/'monthly.csv',index=False);pd.DataFrame(paired).to_csv(O/'paired.csv',index=False);pd.DataFrame(forensics).to_csv(O/'context_forensics.csv',index=False)
for scope,lo in [('all',1),('frozen',6)]:
 d=q[q.month>=lo].groupby('model').sum(numeric_only=True).drop(columns='month').reset_index();d['accuracy']=d.wins/d.trades;d['known_accuracy']=d.wins/d.strict;d['pf']=d.gross_profit_cents/-d.gross_loss_cents;d['net_per_trade']=d.net_cents/100/d.trades;d['trades_per_day']=d.trades/d.active_days;d['exclusive_accuracy']=d.correct/d.exclusive;d.to_csv(O/f'{scope}.csv',index=False);print(scope,d[['model','trades','accuracy','net_cents','pf','exclusive_accuracy']].to_string(index=False),flush=True)

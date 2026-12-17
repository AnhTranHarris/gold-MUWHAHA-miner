"""One direction per entry, exact integer-cent 30s oracle grade, unknown coverage stays in denominator."""
import numpy as np,pandas as pd
from pathlib import Path
O=Path(__file__).parent;T=Path('/tmp/aovl7');P=Path('/tmp/aovl6');V=Path('/tmp/aovl5')
R=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('sel','<i4'),('base_side','<i4'),('group','<i4',(5,)),('p','<f4',(12,)),('y','<i4',(2,))],align=True)
U=np.dtype([('side','<i4'),('score','<f4'),('actual','<f4'),('virt','<f4')]);rows=[];pair=[];forensic=[];feature=[]
models=['R17_actual','R18_virtual','R19_ridge','R19_tree','R19_joint','R20_dual_memory','R20_deferral','R20_deferral_cash','R21_broad_matched','R21_broad_cash','R21_dynamic','R21_dynamic_broad']
for m in range(1,10):
 a=np.fromfile(T/f'input{m}.bin',R); parent=np.fromfile(T/f'parent{m}.bin',U); broad=np.fromfile(T/f'broad{m}.bin',U);v5=np.load(V/f'pred{m}.npz');hs=np.fromfile(T/f'heads{m}.bin','f4').reshape(-1,14);g=np.memmap(T/f'geometry{m}.bin','f4','r').reshape(-1,192); assert len(g)==len(a)
 # Forensics: parent selected direction and best profitable correction at same entry. Cohorts never become a live feature.
 j=np.flatnonzero((parent['side']>=0)&(a['valid']>0));s=parent['side'][j];y=a['y'][j];v=y[np.arange(len(j)),s];alt=y[np.arange(len(j)),1-s];sig=np.sum((hs[j,10:14]>0)*np.array([8,4,2,1]),axis=1)
 for side in range(2):
  mask=s==side;categories={'rescue':(v<=0)&(alt>0),'damage':(v>0)&(alt<=0),'better_both':(v>0)&(alt>v),'retain_both':(alt>0)&(v>=alt),'neither':(v<=0)&(alt<=0)}
  for label,cohort in categories.items():
   k=mask&cohort;idx=j[k];
   if not len(idx):continue
   for w in range(8):
    base=w*24+12*side; vals=g[idx][:,[base+q for q in [0,1,3,5,6,8,9]]];feature.append(dict(month=m,parent_side=side,cohort=label,window=w,n=len(idx),**{f'feature_{q}_mean':float(vals[:,p].mean()) for p,q in enumerate([0,1,3,5,6,8,9])}))
  for state in np.unique(a['group'][j,1]):
   for dis in np.unique(sig):
    k=mask&(a['group'][j,1]==state)&(sig==dis)
    if k.any():forensic.append(dict(month=m,side=side,context=int(state),signature=int(dis),trades=int(k.sum()),rescue=int((k&categories['rescue']).sum()),damage=int((k&categories['damage']).sum()),better_both=int((k&categories['better_both']).sum()),regret_cents=int(np.maximum(alt[k]-v[k],0).sum(dtype='int64'))))
 for name,o in [('v6_stream',parent),('v6_broad',broad)]+[(n,np.fromfile(T/f'm{m}_{n}.bin',U)) for n in models]:
  assert len(o)==len(a) and np.isin(o['side'],[-1,0,1]).all();i=np.flatnonzero(o['side']>=0);s=o['side'][i];good=a['valid'][i]>0;y=a['y'][i];v=y[np.arange(len(i)),s];p=v[good];best=y.max(1);exclusive=(np.sum(y>0,axis=1)==1)&good;x=dict(month=m,model=name,trades=len(i),strict=int(good.sum()),unknown=int((~good).sum()),wins=int((p>0).sum()),losses=int((p<0).sum()),breakeven=int((p==0).sum()),gross_profit_cents=int(p[p>0].sum(dtype='int64')),gross_loss_cents=int(p[p<0].sum(dtype='int64')),net_cents=int(p.sum(dtype='int64')),regret_cents=int((best[good]-p).sum(dtype='int64')),exclusive=int(exclusive.sum()),correct=int((exclusive&(v>0)).sum()),active_days=len(np.unique(a['t'][i]//86400000)),positive15=int(((v5['y'][i,s,0]>0)&v5['v'][i,0]).sum()),late_positive=int(((v5['y'][i,s,2]>0)&good).sum()))
  for side,lab in [(0,'buy'),(1,'sell')]:
   k=s==side;x[lab+'_trades']=int(k.sum());x[lab+'_wins']=int((k&good&(v>0)).sum());x[lab+'_net_cents']=int(v[k&good].sum(dtype='int64'))
  rows.append(x)
  for label,b in [('v6_stream',parent),('v6_broad',broad)]:
   if np.array_equal(o['side']>=0,b['side']>=0):
    bside=b['side'][i];pv=y[np.arange(len(i)),bside];pair.append(dict(month=m,model=name,control=label,switched=int((s!=bside).sum()),rescued=int((good&(pv<=0)&(v>0)).sum()),damaged=int((good&(pv>0)&(v<=0)).sum()),net_delta_cents=int((v[good]-pv[good]).sum(dtype='int64'))))
 print('graded',m,flush=True)
df=pd.DataFrame(rows);df.to_csv(O/'monthly.csv',index=False);pd.DataFrame(pair).to_csv(O/'paired.csv',index=False);pd.DataFrame(forensic).to_csv(O/'context_forensics.csv',index=False);pd.DataFrame(feature).to_csv(O/'geometry_forensics.csv',index=False)
for name,mask in [('all',df.month>=1),('development',df.month<=4),('may',df.month==5),('frozen',df.month>=6)]:
 d=df[mask].groupby('model').sum(numeric_only=True).drop(columns='month').reset_index();d['accuracy']=d.wins/d.trades;d['known_accuracy']=d.wins/d.strict;d['pf']=d.gross_profit_cents/-d.gross_loss_cents;d['net_per_trade']=d.net_cents/100/d.trades;d['trades_per_day']=d.trades/d.active_days;d['exclusive_accuracy']=d.correct/d.exclusive;d.to_csv(O/f'{name}.csv',index=False);print(name,d[['model','trades','accuracy','net_cents','exclusive_accuracy']].to_string(index=False),flush=True)

"""Grade the broader-population specialists at identical broad schedules, plus dynamic variants."""
import numpy as np,pandas as pd,subprocess
from pathlib import Path
O=Path(__file__).parent;T=Path('/tmp/aovl7');B=T/'broad_run';R=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('sel','<i4'),('base_side','<i4'),('group','<i4',(5,)),('p','<f4',(12,)),('y','<i4',(2,))],align=True);U=np.dtype([('side','<i4'),('score','<f4'),('actual','<f4'),('virt','<f4')]); rows=[];pairs=[]
# Duplicate schedules of same formulas are omitted. All distinct variants retained.
models={'R22_prototype_actual':'R17_actual','R22_prototype_virtual':'R18_virtual','R22_prototype_delta':'R19_ridge','R23_broad_tree':'R19_tree','R23_joint':'R19_joint','R24_prototype_memory':'R20_dual_memory','R24_deferral':'R20_deferral','R24_deferral_cash':'R20_deferral_cash','R24_dynamic':'R21_dynamic','R24_dynamic_broad':'R21_dynamic_broad'}
for m in range(1,10):
 a=np.fromfile(B/f'input{m}.bin',R);base=np.fromfile(B/f'parent{m}.bin',U);v5=np.load(Path('/tmp/aovl5')/f'pred{m}.npz')
 for name,o in [('v6_broad',base)]+[(k,np.fromfile(B/f'm{m}_{n}.bin',U)) for k,n in models.items()]:
  assert len(o)==len(a) and np.isin(o['side'],[-1,0,1]).all();i=np.flatnonzero(o['side']>=0);s=o['side'][i];g=a['valid'][i]>0;y=a['y'][i];v=y[np.arange(len(i)),s];p=v[g];ex=(np.sum(y>0,axis=1)==1)&g;d=dict(month=m,model=name,trades=len(i),strict=int(g.sum()),unknown=int((~g).sum()),wins=int((p>0).sum()),losses=int((p<0).sum()),breakeven=int((p==0).sum()),gross_profit_cents=int(p[p>0].sum(dtype='int64')),gross_loss_cents=int(p[p<0].sum(dtype='int64')),net_cents=int(p.sum(dtype='int64')),regret_cents=int((y.max(1)[g]-p).sum(dtype='int64')),exclusive=int(ex.sum()),correct=int((ex&(v>0)).sum()),active_days=len(np.unique(a['t'][i]//86400000)),positive15=int(((v5['y'][i,s,0]>0)&v5['v'][i,0]).sum()),late_positive=int(((v5['y'][i,s,2]>0)&g).sum()))
  for side,lab in [(0,'buy'),(1,'sell')]:
   k=s==side;d[lab+'_trades']=int(k.sum());d[lab+'_wins']=int((k&g&(v>0)).sum());d[lab+'_net_cents']=int(v[k&g].sum(dtype='int64'))
  rows.append(d)
  if np.array_equal(o['side']>=0,base['side']>=0):
   b=base['side'][i];pv=y[np.arange(len(i)),b];pairs.append(dict(month=m,model=name,switched=int((s!=b).sum()),rescued=int((g&(pv<=0)&(v>0)).sum()),damaged=int((g&(pv>0)&(v<=0)).sum()),net_delta_cents=int((v[g]-pv[g]).sum(dtype='int64'))))
q=pd.DataFrame(rows);q.to_csv(O/'broad_monthly.csv',index=False);pd.DataFrame(pairs).to_csv(O/'broad_paired.csv',index=False)
for name,mask in [('all',q.month>=1),('may',q.month==5),('frozen',q.month>=6)]:
 d=q[mask].groupby('model').sum(numeric_only=True).drop(columns='month').reset_index();d['accuracy']=d.wins/d.trades;d['known_accuracy']=d.wins/d.strict;d['pf']=d.gross_profit_cents/-d.gross_loss_cents;d['net_per_trade']=d.net_cents/100/d.trades;d['trades_per_day']=d.trades/d.active_days;d['exclusive_accuracy']=d.correct/d.exclusive;d.to_csv(O/f'broad_{name}.csv',index=False);print(name,d[['model','trades','accuracy','net_cents','exclusive_accuracy']].to_string(index=False),flush=True)
# Separate frozen-prefix/mutation check on the broad specialist router.
D=T/'qa_broad';D.mkdir(exist_ok=True);n=6000;a=np.fromfile(B/'input1.bin',R)[:n].copy();np.fromfile(B/'heads1.bin','f4').reshape(-1,14)[:n].tofile(D/'heads1.bin');
for k in ['parent','broad']:np.fromfile(B/f'{k}1.bin',U)[:n].tofile(D/f'{k}1.bin')
a.tofile(D/'input1.bin');subprocess.run([str(T/'router'),str(D)+'/',str(D)+'/one_', '1'],check=True,stdout=subprocess.DEVNULL);mask=a['t']+32000>a['dt'][-1];a['y'][mask]=-99999;a['valid'][mask]=1-a['valid'][mask];a.tofile(D/'input1.bin');subprocess.run([str(T/'router'),str(D)+'/',str(D)+'/two_', '1'],check=True,stdout=subprocess.DEVNULL);rc=[]
for k in sorted(D.glob('one_m1_*.bin')):
 suffix=k.name.removeprefix('one_');x=np.fromfile(k,U);y=np.fromfile(D/('two_'+suffix),U);z=np.fromfile(B/suffix,U)[:n];assert np.array_equal(x,y) and np.array_equal(x,z),suffix;rc.append(dict(model=suffix,decisions=n,mutated_unmatured_rows=int(mask.sum())))
pd.DataFrame(rc).to_csv(O/'broad_router_qa.csv',index=False)

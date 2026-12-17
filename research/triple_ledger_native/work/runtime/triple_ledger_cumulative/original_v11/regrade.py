"""Independent integer-cent regrade from saved one-side decision streams.
No model evaluation or fitting; exact historical candidate labels, unknowns excluded from cash.
"""
from pathlib import Path
import hashlib,zipfile,io
import numpy as np,pandas as pd
O=Path(__file__).resolve().parent;T=Path('/tmp/aovl11');P=Path('/tmp/aovl7');A=O.parent/'AOVL30_v10_competitive_entry_research.zip';R=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('sel','<i4'),('base_side','<i4'),('group','<i4',(5,)),('p','<f4',(12,)),('y','<i4',(2,))],align=True);E=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('reason','<i4'),('native','<i4'),('y','<i4',(2,))],align=True)
def decode(f,nm,n):
 a=np.unpackbits(f[nm+'_chosen'])[:n].astype(bool);b=np.unpackbits(f[nm+'_sell'])[:n].astype(bool);assert not np.any(b&~a);return np.where(a,b,-1).astype('i1')
def grade(a,o):
 i=np.flatnonzero(o>=0);s=o[i];k=a['valid'][i]>0;v=a['y'][i,s];y=v[k];ex=k&(np.sum(a['y'][i]>0,axis=1)==1);d=dict(trades=len(i),strict=int(k.sum()),unknown=int((~k).sum()),wins=int((y>0).sum()),losses=int((y<0).sum()),breakeven=int((y==0).sum()),gross_profit_cents=int(y[y>0].sum(dtype='i8')),gross_loss_cents=int(y[y<0].sum(dtype='i8')),net_cents=int(y.sum(dtype='i8')),wins20=int((y>20).sum()),net20=int((y-20).sum(dtype='i8')),exclusive=int(ex.sum()),exclusive_correct=int((ex&(v>0)).sum()),regret_cents=int((a['y'][i][k].max(1)-y).sum(dtype='i8')))
 for j,name in enumerate(('buy','sell')):
  b=s==j;d[name+'_trades']=int(b.sum());d[name+'_wins']=int((b&k&(v>0)).sum());d[name+'_net_cents']=int(v[b&k].sum(dtype='i8'))
 return d
rows=[];receipts=[];paired=[];books={};prefix=O/'event_decisions_0_1.npz';event_ok=prefix.exists()
# The entire model and event clocks remain separate; don't double-count R40.
with zipfile.ZipFile(A) as arc:
 parent_receipt=pd.read_csv(io.BytesIO(arc.read('AOVL30_v10/decision_receipt.csv')))
 for m in range(1,10):
  a=np.fromfile(P/f'input{m}.bin',R);e=np.fromfile(T/f'e{m}.events',E);assert len(a)==len(np.memmap(T/f'm{m}.feat','f4','r').reshape(-1,370))
  for mode in (0,1):
   with np.load(io.BytesIO(arc.read(f'AOVL30_v10/expanded_decisions_{mode}_{m}.npz')),allow_pickle=False) as p:parent=decode(p,'R40_coverage',len(a))
   f=O/f'decisions_{mode}_{m}.npz'
   with np.load(f,allow_pickle=False) as z:
    assert int(z['n'])==len(a)
    for nm in [k[:-7] for k in z.files if k.endswith('_chosen')]:
     o=decode(z,nm,len(a));h=hashlib.sha256(o.tobytes()).hexdigest();
     if nm in ('R19_R23','R40','R44'):
      key={'R19_R23':'parent','R40':'R40_coverage','R44':'R44_joint'}[nm];old=parent_receipt[(parent_receipt.schedule==mode)&(parent_receipt.month==m)&(parent_receipt.model==key)];assert len(old)==1 and h==old.sha256.iloc[0]
     d=grade(a,o);d.update(schedule=mode,month=m,model=nm,native_trades=d['trades'],event_trades=0,event_wins=0,event_net_cents=0,event_unknown=0,native_retained=int(((o>=0)&(parent>=0)).sum()),native_added=int(((o>=0)&(parent<0)).sum()),native_removed=int(((o<0)&(parent>=0)).sum()),active_days=len(np.unique(a['t'][o>=0]//86400000)));rows.append(d);receipts.append(dict(schedule=mode,month=m,model=nm,native_sha256=h,event_sha256=''));i=np.flatnonzero((o>=0)&(parent>=0)&(a['valid']>0));v=a['y'][i,o[i]];w=a['y'][i,parent[i]];paired.append(dict(schedule=mode,month=m,model=nm,matched=len(i),switched=int((o[i]!=parent[i]).sum()),rescued=int(((v>0)&(w<=0)).sum()),damaged=int(((v<=0)&(w>0)).sum()),delta_cents=int((v-w).sum(dtype='i8'))))
   for f in (O/f'event_decisions_{mode}_{m}.npz',O/f'competitive_decisions_{mode}_{m}.npz'):
    if not f.exists():continue
    with np.load(f,allow_pickle=False) as z:
     assert int(z['native_n'])==len(a) and int(z['event_n'])==len(e)
     for nm in [k[:-14] for k in z.files if k.endswith('_native_chosen')]:
      o=decode(z,nm+'_native',len(a));p=decode(z,nm+'_event',len(e));
      if nm=='R40':assert np.array_equal(o,parent) and not np.any(p>=0);continue
      d=grade(a,o);v=grade(e,p);g={k:d[k]+v[k] for k in d};g.update(schedule=mode,month=m,model=nm,native_trades=d['trades'],event_trades=v['trades'],event_wins=v['wins'],event_net_cents=v['net_cents'],event_unknown=v['unknown'],native_retained=int(((o>=0)&(parent>=0)).sum()),native_added=int(((o>=0)&(parent<0)).sum()),native_removed=int(((o<0)&(parent>=0)).sum()),active_days=len(np.unique(np.r_[a['t'][o>=0]//86400000,e['t'][p>=0]//86400000])));rows.append(g);receipts.append(dict(schedule=mode,month=m,model=nm,native_sha256=hashlib.sha256(o.tobytes()).hexdigest(),event_sha256=hashlib.sha256(p.tobytes()).hexdigest()))
      # Independent 30s capacity audit of actual executions, with conservative equality semantics. Failed fills only consume extra capacity; this is a necessary condition, not full replay.
      tt=np.r_[a['dt'][o>=0],e['dt'][p>=0]];ff=np.r_[a['t'][o>=0],e['t'][p>=0]];order=np.argsort(tt,kind='stable');ends=np.sort(ff+30000);active=np.arange(len(tt))-np.searchsorted(ends,tt[order],side='left');assert active.max(initial=0)<3,(m,mode,nm,active.max())
      i=np.flatnonzero((o>=0)&(parent>=0)&(a['valid']>0));v=a['y'][i,o[i]];w=a['y'][i,parent[i]];paired.append(dict(schedule=mode,month=m,model=nm,matched=len(i),switched=int((o[i]!=parent[i]).sum()),rescued=int(((v>0)&(w<=0)).sum()),damaged=int(((v<=0)&(w>0)).sum()),delta_cents=int((v-w).sum(dtype='i8'))))
  print('regraded',m,flush=True)
x=pd.DataFrame(rows);assert len(x)==9*2*19,(len(x),'missing grade rows');assert not x.duplicated(['schedule','month','model']).any();x.to_csv(O/'monthly.csv',index=False);pd.DataFrame(receipts).to_csv(O/'decision_receipt.csv',index=False);pd.DataFrame(paired).to_csv(O/'paired.csv',index=False)
for tag,d in [('all',x),('feb_sep',x[x.month>=2]),('jun_sep',x[x.month>=6])]:
 g=d.groupby(['schedule','model']).sum(numeric_only=True).drop(columns='month').reset_index();g['accuracy']=g.wins/g.trades;g['known_accuracy']=g.wins/g.strict;g['net_per_trade']=g.net_cents/g.trades/100;g['pf']=g.gross_profit_cents/-g.gross_loss_cents;g['trades_per_day']=g.trades/g.active_days;g['exclusive_accuracy']=g.exclusive_correct/g.exclusive;g.to_csv(O/f'{tag}.csv',index=False)
# Require complete scorecard match when the run produced all 9 months; use decision data as canonical grade.
for path in (O/'monthly_0.csv',O/'monthly_1.csv',O/'event_monthly.csv',O/'competitive_monthly.csv'):
 if not path.exists():continue
 q=pd.read_csv(path);keys=['schedule','month','model'];q=q.merge(x,on=keys,suffixes=('_old','_new'),validate='one_to_one');assert len(q)>0
 for k in ('trades','strict','wins','net_cents'):assert np.array_equal(q[k+'_old'],q[k+'_new']),(path,k)
print('verified decision-stream rows',len(x),flush=True)

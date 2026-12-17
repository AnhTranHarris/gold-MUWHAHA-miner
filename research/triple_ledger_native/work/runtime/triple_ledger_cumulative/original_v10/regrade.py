"""Recompute grades from exact sealed decision bits and source-verified oracle labels."""
import hashlib,zipfile,io
from pathlib import Path
import numpy as np,pandas as pd
O=Path(__file__).resolve().parent;T=Path('/tmp/aovl10');P=Path('/tmp/aovl7');V8=Path('/tmp/aovl8');R=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('sel','<i4'),('base_side','<i4'),('group','<i4',(5,)),('p','<f4',(12,)),('y','<i4',(2,))],align=True)
def read(z,name):
 n=int(z['n']);sel=np.unpackbits(z[name+'_chosen'])[:n].astype(bool);s=np.unpackbits(z[name+'_sell'])[:n].astype(bool);assert not (s&~sel).any();return np.where(sel,s,-1).astype('i1')
rows=[];receipts=[];paired=[];stress=[];forensics=[];books={0:[],1:[]};perfect={0:[],1:[]};source=pd.read_csv(O/'source_receipt.csv')
with zipfile.ZipFile(O.parent/'AOVL30_v9_economic_resilience_research.zip') as zp:old=pd.read_csv(io.BytesIO(zp.read('AOVL30_v9/decision_receipt.csv')))
for m in range(1,10):
 a=np.fromfile(P/f'input{m}.bin',R);n=len(a);lab=np.memmap(T/f'm{m}.label','i4','r').reshape(-1,2,6);g=a['valid']>0;assert np.array_equal(lab[g,:,0],a['y'][g]);d=np.memmap(V8/f'm{m}.stress','i4','r').reshape(-1,3,3);cov=np.fromfile(T/f'm{m}.coverage','f4')
 for mode in (0,1):
  with np.load(O/f'decisions_{mode}_{m}.npz',allow_pickle=False) as z:parent=read(z,'parent')
  for prefix in ('','expanded_','corrected_'):
   with np.load(O/f'{prefix}decisions_{mode}_{m}.npz',allow_pickle=False) as z:
    assert int(z['n'])==n
    for key in z.files:
     if not key.endswith('_chosen'):continue
     name=key[:-7];o=read(z,name);sha=hashlib.sha256(o.tobytes()).hexdigest();receipts.append(dict(schedule=mode,month=m,model=name,n=n,sha256=sha));known=old[(old.schedule==mode)&(old.month==m)&(old.model==('R35_margin_memory' if name=='R35_margin' else name))];
     if len(known):assert sha==known.side_sha256.iloc[0]
     ix=np.flatnonzero(o>=0);s=o[ix];ok=g[ix];v=lab[ix,s,0];val=v[ok];l=lab[ix,s][ok];win=ok&(v>0);day=a['t'][ix]//86400000;ex=ok&(np.sum(a['y'][ix]>0,axis=1)==1);r=dict(schedule=mode,month=m,model=name,trades=len(ix),strict=int(ok.sum()),unknown=int((~ok).sum()),wins=int(win.sum()),losses=int((val<0).sum()),breakeven=int((val==0).sum()),gross_profit_cents=int(np.sum(np.maximum(val,0),dtype='i8')),gross_loss_cents=int(np.sum(np.minimum(val,0),dtype='i8')),net_cents=int(val.sum(dtype='i8')),wins20=int((val>20).sum()),net20=int((val-20).sum(dtype='i8')),prepeak_adverse_cents=int(l[:,1].sum(dtype='i8')),positive_episode_ms=int(l[:,2].sum(dtype='i8')),excess_area_cents=int(l[:,4].sum(dtype='i8')),active_days=len(np.unique(day)),new=int((parent[ix]<0).sum()),removed=int(((parent>=0)&(o<0)).sum()),exclusive=int(ex.sum()),exclusive_correct=int((ex&win).sum()),regret_cents=int((a['y'][ix][ok].max(1)-val).sum(dtype='i8')))
     for j,side in enumerate(('buy','sell')):
      k=s==j;r[side+'_trades']=int(k.sum());r[side+'_wins']=int((k&win).sum());r[side+'_net_cents']=int(v[k&ok].sum(dtype='i8'))
     rows.append(r);match=g&(o>=0)&(parent>=0);i=np.flatnonzero(match);u=lab[i,o[i],0];w=lab[i,parent[i],0];paired.append(dict(schedule=mode,month=m,model=name,matched=len(i),switched=int((o[i]!=parent[i]).sum()),rescued=int(((u>0)&(w<=0)).sum()),damaged=int(((u<=0)&(w>0)).sum()),net_delta_cents=int((u-w).sum(dtype='i8'))))
     for k,delay in enumerate((100,250,500)):
      known=d[ix,k,0]>0;w=d[ix,k,1+s];stress.append(dict(schedule=mode,month=m,model=name,scenario=f'delay_{delay}ms',trades=len(ix),strict=int(known.sum()),wins=int((known&(w>0)).sum()),net_cents=int(w[known].sum(dtype='i8'))))
     for cost in (5,10,20):stress.append(dict(schedule=mode,month=m,model=name,scenario=f'extra_{cost}c',trades=len(ix),strict=int(ok.sum()),wins=int((val>cost).sum()),net_cents=int((val-cost).sum(dtype='i8'))))
     if name in ('parent','R40_coverage','R44_joint'):
      # Causal coverage forecast bands are diagnostic only, not future-label filters.
      bands=np.minimum(9,(cov[ix]*10).astype(int))
      for j in range(10):
       k=bands==j;forensics.append(dict(schedule=mode,month=m,model=name,band=j,trades=int(k.sum()),strict=int((k&ok).sum()),wins=int((k&win).sum()),net_cents=int(v[k&ok].sum(dtype='i8'))))
     if name=='R40_coverage':
      # Compact source-exact record: month-local quote ordinal; first peak time; unknown rows marked with sentinel.
      bt=np.dtype([('month','u1'),('candidate','i4'),('entry_ordinal','i4'),('entry_ms','i8'),('side','i1'),('valid','u1'),('exit_ms','i8'),('net_cents','i4')]);b=np.empty(len(ix),bt);b['month']=m;b['candidate']=ix;b['entry_ordinal']=a['f'][ix];b['entry_ms']=a['t'][ix];b['side']=s;b['valid']=ok;b['exit_ms']=np.where(ok,a['t'][ix]+lab[ix,s,5],-1);b['net_cents']=np.where(ok,v,-2147483648);books[mode].append(b)
      py=lab[ix,:,0];best=py.argmax(1);k=ok&(py.max(1)>0)&(py[:,0]!=py[:,1]);b=b[k].copy();j=ix[k];bs=best[k];b['side']=bs;b['exit_ms']=a['t'][j]+lab[j,bs,5];b['net_cents']=lab[j,bs,0];perfect[mode].append(b)
 print('regraded',m,flush=True)
x=pd.DataFrame(rows);orig=pd.concat([pd.read_csv(O/f'{prefix}monthly_{mode}.csv') for prefix in ('','expanded_','corrected_') for mode in (0,1)],ignore_index=True);keys=['schedule','month','model'];cols=['trades','strict','wins','net_cents'];merged=orig[keys+cols].merge(x[keys+cols],on=keys,suffixes=('_old','_new'),validate='one_to_one');assert len(merged)==len(orig)==len(x);assert all((merged[c+'_old']==merged[c+'_new']).all() for c in cols);x.to_csv(O/'monthly.csv',index=False);pd.DataFrame(receipts).to_csv(O/'decision_receipt.csv',index=False);pd.DataFrame(paired).to_csv(O/'paired.csv',index=False);pd.DataFrame(forensics).to_csv(O/'coverage_forensics.csv',index=False)
for name,subset in [('all',x),('feb_sep',x[x.month>=2]),('jun_sep',x[x.month>=6])]:
 q=subset.groupby(['schedule','model']).sum(numeric_only=True).drop(columns='month').reset_index();q['accuracy']=q.wins/q.trades;q['known_accuracy']=q.wins/q.strict;q['trades_per_day']=q.trades/q.active_days;q['pf']=q.gross_profit_cents/-q.gross_loss_cents;q['net_per_trade']=q.net_cents/q.trades/100;q['mean_adverse_before_peak']=q.prepeak_adverse_cents/q.strict/100;q['mean_positive_episode_seconds']=q.positive_episode_ms/q.strict/1000;q['mean_excess_area']=q.excess_area_cents/q.strict/100;q['exclusive_accuracy']=q.exclusive_correct/q.exclusive;q.to_csv(O/f'{name}.csv',index=False)
s=pd.DataFrame(stress);s.to_csv(O/'stress_monthly.csv',index=False);s=s.groupby(['schedule','model','scenario']).sum(numeric_only=True).drop(columns='month').reset_index();s['accuracy']=s.wins/s.trades;s.to_csv(O/'stress_all.csv',index=False)
br=[]
for mode in (0,1):
 b=np.concatenate(books[mode]);v=np.concatenate(perfect[mode]);np.savez_compressed(O/f'R40_actual_{mode}.npz',rows=b);np.savez_compressed(O/f'R40_perfect_{mode}.npz',rows=v);br.append(dict(schedule=mode,actual_rows=len(b),strict=int(b['valid'].sum()),actual_net_cents=int(b['net_cents'][b['valid']>0].sum(dtype='i8')),perfect_rows=len(v),perfect_net_cents=int(v['net_cents'].sum(dtype='i8'))))
pd.DataFrame(br).to_csv(O/'book_receipt.csv',index=False);print('verified decision streams and scorecard rows',len(x),'exact source quote alignment',int(source.candidates.sum()),flush=True)

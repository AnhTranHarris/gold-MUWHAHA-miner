"""Independent integer-cent grade, strict input and shared occupancy checks, scalar path labels.
Preserve delta book of changed executions (same perfect book, same entry ordinals).
"""
from research import *
B=np.dtype([('month','u1'),('population','u1'),('candidate','i4'),('entry_ordinal','i4'),('entry_ms','i8'),('old_side','i1'),('side','i1'),('valid','u1'),('exit_ordinal','i4'),('exit_ms','i8'),('net_cents','i4')])
source=pd.concat([pd.read_csv(O/'monthly.csv'),pd.read_csv(O/'path_monthly.csv').query("model!='parent'"),pd.read_csv(O/'coop_monthly.csv').query("model!='parent'")]);rows=[];rec=[];stress=[];qa=[];deltas=[[],[]];rng=np.random.default_rng(1201)
# Pick named checkpoints by primary score: best simultaneous matched accuracy and cash, retain controls.
summary=pd.concat([pd.read_csv(O/'all.csv'),pd.read_csv(O/'path_all.csv').query("model!='parent'"),pd.read_csv(O/'coop_all.csv').query("model!='parent'")]).set_index(['schedule','model']);champ=[]
for mode in (0,1):
 z=summary.loc[mode];p=z.loc['parent'];g=z[(z.wins>=p.wins)&(z.net_cents>=p.net_cents)].sort_values(['wins','net_cents'],ascending=False);champ.append(g.index[0]);
print('champions',champ,flush=True)
with zipfile.ZipFile(A) as arc:
 for m in range(1,10):
  a=np.fromfile(P/f'input{m}.bin',R);e=np.fromfile(V/f'e{m}.events',E);n=len(a);y=np.concatenate([a['y'],e['y']]);v=np.r_[a['valid'],e['valid']];dt=np.r_[a['dt'],e['dt']];t=np.r_[a['t'],e['t']];f=np.r_[a['f'],e['f']];q=np.memmap(f'/tmp/aovl2/raw/month{m:02}.bin',Q,'r');lab=np.concatenate([np.memmap(T/f'path{m}.native','i4','r').reshape(-1,2,6),np.memmap(T/f'path{m}.event','i4','r').reshape(-1,2,6)]);
  for i in rng.choice(np.flatnonzero(v>0),200,False):
   j=f[i];end=np.searchsorted(q['t'],q['t'][j]+30000,side='right');tt=q['t'][j+1:end]-q['t'][j];Y=np.column_stack([q['b'][j+1:end]-q['a'][j]-2,q['b'][j]-q['a'][j+1:end]-2]);durs=np.minimum(q['t'][j+2:end+1]-q['t'][j+1:end],30000-tt)
   for s in (0,1):
    z=Y[:,s];k=np.argmax(z);r=[int(tt[z>0].min(initial=30001)),int(tt[z>20].min(initial=30001)),int(z[:k+1].min(initial=0)),int(z[tt<=5000].max(initial=-100000)),int(z[tt<=15000].max(initial=-100000)),int(durs[z>0].sum())];assert np.array_equal(r,lab[i,s]);assert int(z.max())==y[i,s]
   qa.append(dict(month=m,candidate=int(i),comparisons=14))
  for mode in (0,1):
   parent=getparent(arc,m,mode,n,len(e));chosen=parent>=0;ii=np.flatnonzero(chosen);order=np.argsort(dt[ii],kind='stable');ends=np.sort(t[ii]+30000);assert (np.arange(len(ii))-np.searchsorted(ends,dt[ii][order],side='left')).max(initial=0)<3
   for fn in (f'decisions_{mode}_{m}.npz',f'path_decisions_{mode}_{m}.npz',f'coop_decisions_{mode}_{m}.npz'):
    with np.load(O/fn,allow_pickle=False) as z:
     for k in z.files:
      if not k.endswith('_native_chosen'):continue
      name=k[:-14];
      if name=='parent' and not fn.startswith('decisions_'):continue
      o=np.r_[decode(z,name+'_native',n),decode(z,name+'_event',len(e))];assert np.array_equal(o>=0,chosen);assert np.all(np.isin(o,[-1,0,1]));ix=np.flatnonzero((o>=0)&(v>0));Y=y[ix,o[ix]];a1=(y[ix]>0).sum(1)==1;metrics=dict(trades=int(chosen.sum()),strict=len(ix),unknown=int(chosen.sum()-len(ix)),wins=int((Y>0).sum()),net_cents=int(Y.sum(dtype='i8')),gross_profit_cents=int(Y[Y>0].sum(dtype='i8')),gross_loss_cents=int(Y[Y<0].sum(dtype='i8')),exclusive_correct=int((a1&(Y>0)).sum()));old=source[(source.month==m)&(source.schedule==mode)&(source.model==name)];assert len(old)<=1;assert not len(old) or all(int(old[k].iloc[0])==j for k,j in metrics.items());full=stats(y,v,o);assert all(full[k]==j for k,j in metrics.items());full.update(month=m,schedule=mode,model=name);rows.append(full);rec.append(dict(month=m,schedule=mode,model=name,sha256=hashlib.sha256(o.tobytes()).hexdigest()));
      for c in (10,20):stress.append(dict(month=m,schedule=mode,model=name,cost_cents=c,trades=int(chosen.sum()),wins=int((Y>c).sum()),net_cents=int((Y-c).sum(dtype='i8'))))
      if name==champ[mode]:
       idx=np.flatnonzero(chosen&(o!=parent));d=np.empty(len(idx),B);d['month']=m;d['population']=idx>=n;d['candidate']=np.where(idx<n,idx,idx-n);d['entry_ordinal']=f[idx];d['entry_ms']=t[idx];d['old_side']=parent[idx];d['side']=o[idx];d['valid']=v[idx];d['exit_ordinal']=-1;d['exit_ms']=-1;d['net_cents']=-2147483648
       for k,i in enumerate(idx):
        if not v[i]:continue
        j=f[i];end=np.searchsorted(q['t'],q['t'][j]+30000,side='right');path=q['b'][j+1:end]-q['a'][j]-2 if o[i]==0 else q['b'][j]-q['a'][j+1:end]-2;ex=j+1+int(path.argmax());d['exit_ordinal'][k]=ex;d['exit_ms'][k]=q['t'][ex];d['net_cents'][k]=path.max();assert d['net_cents'][k]==y[i,o[i]]
       deltas[mode].append(d)
  print('regraded',m,flush=True)
assert len(rows)==252;source=pd.DataFrame(rows);test=source.groupby(['schedule','model']).sum(numeric_only=True);assert all(np.array_equal(test[k].sort_index(),summary[k].sort_index()) for k in ('trades','wins','net_cents','strict'));source.to_csv(O/'independent_regrade.csv',index=False);pd.DataFrame(rec).to_csv(O/'all_decision_receipt.csv',index=False);pd.DataFrame(qa).to_csv(O/'path_scalar_qa.csv',index=False);pd.DataFrame(stress).to_csv(O/'stress_cost_monthly.csv',index=False);source.to_csv(O/'complete_monthly.csv',index=False)
for tag,d in [('complete_all',source),('complete_jun_sep',source[source.month>=6])]:
 g=d.groupby(['schedule','model']).sum(numeric_only=True).drop(columns='month').reset_index();g['accuracy']=g.wins/g.trades;g['known_accuracy']=g.wins/g.strict;g['exclusive_accuracy']=g.exclusive_correct/g.exclusive;g['net_per_trade']=g.net_cents/g.trades/100;g['pf']=g.gross_profit_cents/-g.gross_loss_cents;g.to_csv(O/f'{tag}.csv',index=False)
rr=[]
for mode in (0,1):
 d=np.concatenate(deltas[mode]);np.savez_compressed(O/f'actual_delta_{mode}.npz',rows=d);rr.append(dict(schedule=mode,champion=champ[mode],changed_rows=len(d),strict=int(d['valid'].sum()),perfect_book='v11 R55_balanced_perfect.npz' if mode==0 else 'v11 R51_broad_perfect.npz'))
pd.DataFrame(rr).to_csv(O/'book_delta_receipt.csv',index=False)

from research import *
rows=[];repl=[]
for m in range(1,10):
 r,p,q=load(m);z=np.load(O/f'decisions{m}.npz');v=r['valid']>0;y=r['y']
 for mode in range(2):
  par=p[:,mode];key=f'{mode}_R131_joint';i=z[key+'_i'];s=z[key+'_s'];assert np.array_equal(i,np.flatnonzero(par>=0));
  for j,new in zip(i[s!=par[i]],s[s!=par[i]]):
   f=int(r['f'][j]);rec=dict(month=m,schedule=mode,fill_ordinal=f,decision_ordinal=f-1,fill_ms=int(q['t'][f]),original_side=int(par[j]),selected_side=int(new),strict=int(v[j]));
   if v[j]:
    hi=np.searchsorted(q['t'],q['t'][f]+30000,'right');qb=q['b'][f+1:hi];qa=q['a'][f+1:hi];eb=f+1+int(qb.argmax());es=f+1+int(qa.argmin());yb=int(q['b'][eb]-q['a'][f]-2);ys=int(q['b'][f]-q['a'][es]-2);assert (yb,ys)==tuple(y[j]);e=eb if new==0 else es;rec.update(buy_peak_cents=yb,sell_peak_cents=ys,selected_peak_cents=(yb,ys)[new],selected_exit_ordinal=e,selected_exit_ms=int(q['t'][e]))
    if max(yb,ys)>0:
     s0=0 if yb>=ys else 1;e=eb if s0==0 else es;rec.update(perfect_side=s0,perfect_peak_cents=max(yb,ys),perfect_exit_ordinal=e,perfect_exit_ms=int(q['t'][e]))
   rows.append(rec)
  for name in ('R134_quality','R134_volume'):
   key=f'{mode}_{name}';s=np.full(len(r),-1,'i1');s[z[key+'_i']]=z[key+'_s'];a=(s>=0)&(par<0);b=(s<0)&(par>=0);ja=np.flatnonzero(a&v);jb=np.flatnonzero(b&v);A=y[ja,s[ja]];B=y[jb,par[jb]];repl.append(dict(month=m,schedule=mode,model=name,added=int(a.sum()),displaced=int(b.sum()),added_wins=int((A>0).sum()),displaced_wins=int((B>0).sum()),added_cents=int(A.sum(dtype='i8')),displaced_cents=int(B.sum(dtype='i8'))))
pd.DataFrame(rows).to_csv(O/'R131_direction_ledger_delta.csv.gz',index=False,compression={'method':'gzip','mtime':0});a=pd.DataFrame(repl);a.to_csv(O/'replacement_monthly.csv',index=False);a.groupby(['schedule','model']).sum(numeric_only=True).reset_index().to_csv(O/'replacement_all.csv',index=False);print('delta rows',len(rows),'strict',sum(r['strict'] for r in rows));print(pd.read_csv(O/'replacement_all.csv').to_string(index=False))

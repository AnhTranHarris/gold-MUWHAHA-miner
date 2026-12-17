from run import *
L=C.CDLL(str(T/'source_relapse.so'));L.source_relapse.argtypes=[C.c_void_p]*4+[C.c_int,C.c_void_p]
a=pd.read_pickle('/tmp/early_source.pkl');assert len(a)==244372 and round(a.net.sum()*100)==31917223
x=a[a.strict&(a.overlaps_any_other_mapped_trade==0)&(a.borrowed_time_outside_nonoverlap_partition==0)];assert len(x)==154689
rows=[]
for m,d in x.groupby('month'):
 q=R.qload(m);f=np.ascontiguousarray(d.entry_quote_ordinal-1,'i4');e=np.ascontiguousarray(d.exit_quote_ordinal-1,'i4');s=np.ascontiguousarray(d.side.eq('SELL'),'i1');assert (q['t'][f]==d.entry_time_msc).all() and (q['t'][e]==d.exit_time_msc).all();o=np.empty((len(d),6),'i4');L.source_relapse(q.ctypes.data,f.ctypes.data,e.ctypes.data,s.ctypes.data,len(d),o.ctypes.data)
 for k,sel in [('loss',d.net.to_numpy()<0),('win',d.net.to_numpy()>0)]:
  z=o[sel];rows.append(dict(month=m,outcome=k,paths=len(z),positive_before_exit=int((z[:,1]>0).sum()),multiple_positive_episodes=int((z[:,1]>=2).sum()),three_or_more_positive_episodes=int((z[:,1]>=3).sum()),median_peak_cents=float(np.median(z[:,0])),median_first_positive_ms=float(np.median(z[z[:,3]>=0,3])) if (z[:,3]>=0).any() else np.nan,median_drawdown_cents=float(np.median(z[:,5]))))
R.N.save_csv(D/'source_relapse_atlas.csv',pd.DataFrame(rows));print(pd.DataFrame(rows).groupby('outcome')[['paths','positive_before_exit','multiple_positive_episodes','three_or_more_positive_episodes']].sum().to_string())
# Reconstruct prior witness frontier, including executable sparse-anchor opportunities versus all ticks.
w=pd.read_csv(P/'remaining_failure_frontier.csv');rows=[]
for m,d in w.groupby('month'):
 q,n,f,s,z,a,dates,times,cohorts=R.inputs(m)
 for _,r in d.iterrows():
  i=int(r.id);ff=f[i];path=PT/f'trace_{r.date}_admission_{int(r.latency)}.npz';v=np.load(path);o=v['o'][v['i']==i][0];ee=o[1];delay=int(r.assigned_delay);j=np.arange(ff+1,ee);ready=np.maximum(j+1,np.searchsorted(times,times[j]+delay,'left'));ok=(ready<ee)&(ready<len(q));j=j[ok];ready=ready[ok];ok=times[ready]-times[ff]<30000;j=j[ok];ready=ready[ok];cash=np.where(s[i],q['b'][ff]-q['a'][ready]-2,q['b'][ready]-q['a'][ff]-2)/100.;mask=np.isin(j,a['j'][a['off'][i]:a['off'][i+1]]);threshold=r.next_rejected_margin-r.balance_before;eligible=cash>=threshold;assert len(cash) and abs(cash.max()-r.best_earlier_cash)<1e-8
  rows.append(dict(date=r.date,latency=int(r.latency),id=i,actual_cash=r.net,threshold=threshold,dense_candidates=len(cash),dense_cover_count=int(eligible.sum()),sparse_candidates=int(mask.sum()),sparse_cover_count=int((mask&eligible).sum()),dense_best=float(cash.max()),sparse_best=float(cash[mask].max()) if mask.any() else np.nan))
R.N.save_csv(D/'failure_anchor_coverage.csv',pd.DataFrame(rows));print(pd.DataFrame(rows).to_string(index=False))

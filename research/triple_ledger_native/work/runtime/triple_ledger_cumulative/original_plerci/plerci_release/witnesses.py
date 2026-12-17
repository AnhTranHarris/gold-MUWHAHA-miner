from release import *
# Known historical witnesses only; never used as independent validation.
old=pd.read_csv(D.parent/'plerci_action'/'remaining_failure_scope.csv');rows=[];events=[]
for m in [3,4]:
 a=Replay(m)
 for w in old[old.key.str.startswith(f'2026-{m:02}')].itertuples():
  _,lo,hi=next(x for x in a.cohorts if x[0]=='day' and a.dates[x[1]]==w.key);lat=int(w.latency);b,br,v=a.run(lo,hi,lat,collect=1);assert abs(br['net']-w.net)<1e-6
  if m==4:orig,rr=a.simulate(lo,hi,6,lat);assert np.array_equal(orig,b)
  else:orig,rr=a.simulate(lo,hi,0,lat);assert np.array_equal(orig,b)
  # All observed distinct events in these historically failed accounts. Replays selected offline only.
  for c in v:
   i,j,take=map(int,c[:3]);act=2 if take else 1;o,r,_=a.run(lo,hi,lat,(i,j,act));assert r['release_changes']==1;done=(b[:,14]>0)&(b[:,1]<=j);assert np.array_equal(done,(o[:,14]>0)&(o[:,1]<=j)) and np.array_equal(b[done],o[done]);assert np.array_equal(o[a.f[lo:hi]<j,0],b[a.f[lo:hi]<j,0]);events.append(dict(month=m,key=w.key,latency=lat,parent=lo+i,ordinal=j,take=take,action=act,base_net=br['net'],net=r['net'],base_eq=br['min_equity'],eq=r['min_equity'],base_closed=br['closed'],closed=r['closed'],late=r['late'],base_late=br['late'],base_loss=br['gross_loss'],loss=r['gross_loss'],prefix=int(done.sum()),**dict(zip(F,c[3:]))));
  z=pd.DataFrame([x for x in events if x['key']==w.key and x['latency']==lat]);rows.append(dict(key=w.key,latency=lat,base_net=br['net'],events=len(v),release=int((v[:,2]==0).sum()),veto=int((v[:,2]==1).sum()),rescue=int((z.net>=0).sum()) if len(z) else 0,rescue_no_added_late=int(((z.net>=0)&(z.late<=z.base_late)).sum()) if len(z) else 0,best_net=float(z.net.max()) if len(z) else np.nan,best_eq=float(z['eq'].max()) if len(z) else np.nan))
  pd.DataFrame(rows).to_csv(D/'witness_summary.csv',index=False);pd.DataFrame(events).to_csv(D/'witness_branches.csv',index=False);print(rows[-1],flush=True)

from pathlib import Path
P=Path(__file__).resolve().parent; A=P.parent/'hg_restart42';s=(A/'run_restart.py').read_text();s=s.replace('P/"restart_engine.so"','P/"engine.so"');s=s.replace('assert L.hg42_enable(h)==1;return h','assert L.hg42_enable(h)==1;assert L.sp43_init(h,experiment,p(advice),p(original_state),p(group),p(legacy))==1;return h');s=s[:s.index('probe=0;out=')]+'''L.sp43_init.argtypes=[r.P,I,r.P,r.P,r.P,r.P];L.sp43_init.restype=I;L.sp43_read.argtypes=[r.P,r.P,r.P,I];L.sp43_read.restype=I
advice=np.ascontiguousarray(np.load('/tmp/hg43/advice_v12.npy',mmap_mode='r')[lo:hi],'f4');vv=np.load('/tmp/hg43/v12_advice.npz');group=np.ascontiguousarray(vv['groups'][lo:hi],'i1');legacy=np.ascontiguousarray(np.load('/tmp/hg43/v12_legacy.npy')[lo:hi],'i1');original_state=np.ascontiguousarray(H['state'][lo:hi],'i1')
for experiment in map(int,os.getenv('EXPERIMENTS','4,5,6,7,8').split(',')):
 out=P/'native_v12'/date/str(cap)/str(lat)/str(policy)/str(experiment);out.mkdir(parents=True,exist_ok=True)
 main=pair();start0=time.perf_counter();advance(main,end);assert all(L.hg_event_finish(h)==1 for h in main)
 for name,h in zip(('observer','active'),main):
  st,o,d=verify_partial(h,end);tr=trace(h);ref=R/'hg_restart42'/'native'/date/str(cap)/str(lat)/str(policy)/(name+'.npz');oldref=R/'hg_entry_capacity31'/'native'/date/str(policy)/route/f'{cap}_{lat}_{name}.npz'
  if experiment==0:
   rr=np.load(ref if ref.exists() else oldref)
   for val,key in [(st,'state'),(o,'o'),(tr,'trace')]:np.testing.assert_array_equal(val,rr[key],err_msg=name+' '+key)
   if 'diag' in rr:np.testing.assert_array_equal(d,rr['diag'])
  rows=np.empty((L.dl41_count(h),23),'i8');assert L.dl41_read(h,p(rows),len(rows))==1
  t=np.empty((n0,12),'f8');top=np.empty((n0,84),'f4');assert L.sp43_read(h,p(t),p(top),n0)==1
  assert (t[:,1]>=0).sum()==(t[:,2]>=0).sum();np.testing.assert_array_equal(t[:,0],fa-1);assert experiment==5 or np.all(t[t[:,1]!=t[:,2],3:5]>0)
  np.testing.assert_array_equal(top,np.memmap('/tmp/hg43/topology_reference.bin','f4','r',shape=(len(F0),84))[lo:hi]);np.testing.assert_array_equal(rows[:,0],f[o[:,0]==1]);assert len(rows)==(o[:,0]==1).sum()
  np.savez_compressed(out/(name+'.npz'),ledger=rows,decision=fa-1,specialist=t,state=st,o=o,f=f,s=s,trace=tr,diag=d)
  settled=o[:,14]>0;net=int(o[settled,5].sum());wins=int((o[settled,5]>0).sum());loss=int((o[settled,5]<0).sum());info=dict(date=date,cap=cap,lat=lat,policy=policy,experiment=experiment,lane=name,rows=len(rows),closed=int(settled.sum()),wins=wins,losses=loss,net_cents=net,min_equity=float(st[2]),drawdown=float(st[4]),changes=int((t[:,1]!=t[:,2]).sum()),actual_covered=int((t[:,3]>0).sum()),virtual_covered=int((t[:,4]>0).sum()),topology_values=int(top.size),reference=experiment==0,receipt_sha=digest(out/(name+'.npz')))
  (out/(name+'.json')).write_text(json.dumps(info,indent=2));print(info,flush=True)
 free(main);assert not a.errors and not errors,(a.errors,errors)
 print('finished',experiment,time.perf_counter()-start0,flush=True)
''';(P/'run_specialist.py').write_text(s)

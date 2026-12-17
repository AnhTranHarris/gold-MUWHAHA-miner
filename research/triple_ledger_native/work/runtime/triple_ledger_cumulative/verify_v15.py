"""Replay V15 native recipients and compare original topology, batch routers and counterfactual labels."""
import numpy as np,subprocess
from v15_source import OriginalV15,D,WIDTH,TARGETS,NAMES,POLICIES

def verify(g,l):
 globals().update(g);globals().update(l);from v15_source import WIDTH,TARGETS,NAMES,POLICIES
 subprocess.run([str(W/'v13_scan_original'),str(W/'v12_native_rows.bin'),str(W/'v12_event_rows.bin'),str(W/'quotes.bin'),str(W/'v13_expected'),str(n)],check=True)
 subprocess.run([str(W/'v14_scan_original'),str(W/'v13_expected.rows'),str(W/'quotes.bin'),str(W/'v14_expected'),str(n)],check=True)
 subprocess.run([str(W/'v15_topology_original'),str(W/'v14_expected.rows'),str(W/'quotes.bin'),str(W/'v15_expected.top')],check=True)
 a=np.fromfile(W/'v14_expected.rows',D);gx=np.fromfile(W/'v14_expected.feat','f4').reshape(-1,72);top=np.fromfile(W/'v15_expected.top','f4').reshape(-1,84);assert len(np.unique(a['f']))==len(a);idx={int(f)-1:i for i,f in enumerate(a['f'])};ref=OriginalV15();Z=ref.static(1,a['pop'],a['mask'],a['pad'],gx,top)
 pa=np.array([np.r_[v14.byid[int(f)-1]['p'][:2],v14.byid[int(f)-1]['o'][[1,8]]] for f in a['f']],'i4');O=ref.batch(1,a,pa,Z);Y=np.column_stack([a['valid'],a['y']]);co=[ref.r['ca'](a,np.ascontiguousarray(pa[:,mode],'i1')) for mode in range(2)];T=np.array([ref.targets(int(pop),int(mask),int(old),yy,oo) for pop,mask,old,yy,oo in zip(a['pop'],a['mask'],a['pad'],Y,O)]);counter=np.column_stack([np.c_[co[mode],np.arcsinh(co[mode][:,1]/100),((pa[:,mode]<0)&(co[mode][:,0]>0)&(a['t']-a['dt']<=2000)).astype(int)] for mode in range(2)])
 cnt=B('hg_aovl_v15_count',[P,I,I,I,I]);read=B('hg_aovl_v15_read',[P,I,I,I,I,I,L,P,P,P,P,P]);m=np.empty(8,'i8');x=np.empty(WIDTH,'f8');o=np.empty(POLICIES,'i4');y=np.empty(3,'i4');p=np.empty(4,'i4');tg=np.empty(TARGETS,'f8');static=final=labels=targets=counterc=early=0;peers=np.zeros((3,3),'i8');seen=set()
 for b in range(3):
  for s in range(2):
   for t in [-2,-1,*[z for z in range(3) if z!=b]]:
    for ts in ([0] if t<0 else [0,1]):
     for k in range(cnt(h,b,s,t,ts)):
      args=(h,b,s,t,ts,k)
      if not read(*args,n-1,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg)):
       assert t>=-1;early+=1;continue
      d,fill,teacher,ready,pop,mask,month,old=map(int,m);assert month==1
      if d==n-1:assert fill==-1 and t==-2;continue
      j=idx[d];seen.add(d);assert pop==a['pop'][j] and mask==a['mask'][j] and old==a['pad'][j] and fill==a['f'][j];exact(x,Z[j]);static+=WIDTH;exact(o,O[j]);exact(p,pa[j]);final+=POLICIES
      if teacher>=0:exact(y,Y[j]);labels+=3;exact(tg[:62],T[j]);targets+=62
      else:exact(y,np.full(3,-100000));assert np.isnan(tg[:62]).all()
      if ready>=0:np.testing.assert_allclose(tg[62:],counter[j],rtol=1e-6,atol=1e-7);counterc+=10
      else:assert np.isnan(tg[62:]).all()
      if t>=0:peers[t,b]+=1;assert ready>=0
      if t==-2:
       assert not read(*args,d-1,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg));assert read(*args,d,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg));assert np.all(o==-2) and np.all(p==-2) and np.all(y==-100000) and np.isnan(tg).all();early+=3
       if teacher>=0:assert read(*args,teacher,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg));assert np.isnan(tg).all();early+=1
       if ready>=0:assert read(*args,ready,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg));assert np.isnan(tg[62:]).all();early+=1
      else:assert not read(*args,ready,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg));early+=1
 assert seen==set(idx);assert all(peers[t,b]>0 for t,b in edges);assert len(v15.byid)==len(a)
 np.savez_compressed(W/'v15_fixture_capture.npz',a=a,geo=gx,top=top,parent=pa)
 return dict(status='PASS',population_counts=[int((a['pop']==k).sum()) for k in range(4)],static_coordinates=static,final_and_context_coordinates=final,label_coordinates=labels,target_coordinates=targets,counter_coordinates=counterc,early_rejections=early,peer_counts={f'{t}->{b}':int(peers[t,b]) for t,b in edges},fit_called=False,scope='Recorded January V15 native recipient replay; original cold-start parent policy only')

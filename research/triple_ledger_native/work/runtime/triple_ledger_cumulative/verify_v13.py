"""Native recipient verification against sealed V13 independent scanner and neighbor executables."""
import numpy as np,subprocess,json
from v13_source import OriginalV13,D,WIDTH,TARGETS,NAMES

def verify(g,l):
 globals().update(g);globals().update(l);from v13_source import WIDTH,TARGETS,NAMES
 subprocess.run([str(W/'v13_scan_original'),str(W/'v12_native_rows.bin'),str(W/'v12_event_rows.bin'),str(W/'quotes.bin'),str(W/'v13_expected'),str(n)],check=True)
 subprocess.run([str(W/'v13_neighbor_original'),str(W/'v13_expected.rows'),str(W/'quotes.bin'),str(W/'v13_expected.neighbor')],check=True)
 a=np.fromfile(W/'v13_expected.rows',D);gx=np.fromfile(W/'v13_expected.feat','f4').reshape(-1,52);near=np.full((len(a),8),-1000000,'i4');near[a['pop']==2]=np.fromfile(W/'v13_expected.neighbor','i4').reshape(-1,8);assert len(np.unique(a['f']))==len(a);idx={int(f)-1:i for i,f in enumerate(a['f'])};ref=OriginalV13();Z=ref.static(1,a['pop'],a['mask'],gx);p=np.array([v12.rows[int(f)-1]['out'][[8,19]] if pop!=2 else [-1,-1] for f,pop in zip(a['f'],a['pop'])],'i4');O=ref.batch(1,a,p,Z);Y=np.column_stack([a['valid'],a['y']]);cnt=B('hg_aovl_v13_count',[P,I,I,I,I]);read=B('hg_aovl_v13_read',[P,I,I,I,I,I,L,P,P,P,P,P,P]);m=np.empty(7,'i8');x=np.empty(WIDTH,'f8');o=np.empty(22,'i4');y=np.empty(3,'i4');nb=np.empty(8,'i4');tg=np.empty(TARGETS,'f8');static=final=labels=neighbors=targets=early=0;peers=np.zeros((3,3),'i8');seen=set();source_counts=np.zeros(3,'i8')
 for b in range(3):
  for s in range(2):
   for t in [-2,-1,*[z for z in range(3) if z!=b]]:
    for ts in ([0] if t<0 else [0,1]):
     for k in range(cnt(h,b,s,t,ts)):
      args=(h,b,s,t,ts,k)
      if not read(*args,n-1,ptr(m),ptr(x),ptr(o),ptr(y),ptr(nb),ptr(tg)):
       assert t>=-1;early+=1;continue # last-frontier teacher cannot be consumed until strictly later quote
      d,fill,teacher,nready,pop,mask,month=map(int,m);assert month==1
      if d==n-1:assert fill==-1 and t==-2;continue
      j=idx[d];seen.add(d);source_counts[pop]+=1;assert pop==a['pop'][j] and mask==a['mask'][j] and fill==a['f'][j];exact(x,Z[j]);static+=WIDTH;exact(o,O[j]);final+=22
      if teacher>=0:exact(y,Y[j]);labels+=3
      else:exact(y,np.full(3,-100000))
      if nready>=0:exact(nb,near[j]);neighbors+=8;np.testing.assert_allclose(tg,ref.targets(pop,mask,Y[j],near[j],O[j]),rtol=0,atol=0,equal_nan=True);targets+=TARGETS
      else:assert np.isnan(tg).all()
      if t>=0:peers[t,b]+=1;assert nready>=0
      if t==-2:
       assert not read(*args,d-1,ptr(m),ptr(x),ptr(o),ptr(y),ptr(nb),ptr(tg));assert read(*args,d,ptr(m),ptr(x),ptr(o),ptr(y),ptr(nb),ptr(tg));assert np.all(o==-2) and np.all(y==-100000) and np.isnan(tg).all();early+=3
       if nready>=0:assert read(*args,nready,ptr(m),ptr(x),ptr(o),ptr(y),ptr(nb),ptr(tg));assert np.isnan(tg).all();early+=1
      else:assert not read(*args,nready,ptr(m),ptr(x),ptr(o),ptr(y),ptr(nb),ptr(tg));early+=1
 assert seen==set(idx);assert all(peers[t,b]>0 for t,b in edges);assert len(v13.byid)==len(a)
 np.savez_compressed(W/'v13_fixture_capture.npz',a=a,geo=gx,near=near,parent=p)
 return dict(status='PASS',native=int((a['pop']==0).sum()),v11_event=int((a['pop']==1).sum()),new_transition=int((a['pop']==2).sum()),strict_new=int(((a['pop']==2)&(a['valid']>0)).sum()),static_coordinates=static,final_coordinates=final,label_coordinates=labels,neighbor_coordinates=neighbors,target_coordinates=targets,early_rejections=early,peer_counts={f'{t}->{b}':int(peers[t,b]) for t,b in edges},source_trigger_counts=[int(((a['pop']==2)&((a['mask']&(1<<k))!=0)).sum()) for k in range(6)],fit_called=False,scope='Recorded January V13 native recipient replay; original cold-start parent policy only')

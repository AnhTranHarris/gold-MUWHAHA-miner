"""Replay native recipients, compare immutable scanner, source batch router and source shadow labels."""
import numpy as np,subprocess
from v14_source import OriginalV14,D,WIDTH,TARGETS,NAMES,POLICIES

def verify(g,l):
 globals().update(g);globals().update(l);from v14_source import WIDTH,TARGETS,NAMES,POLICIES
 subprocess.run([str(W/'v13_scan_original'),str(W/'v12_native_rows.bin'),str(W/'v12_event_rows.bin'),str(W/'quotes.bin'),str(W/'v13_expected'),str(n)],check=True)
 subprocess.run([str(W/'v14_scan_original'),str(W/'v13_expected.rows'),str(W/'quotes.bin'),str(W/'v14_expected'),str(n)],check=True)
 a=np.fromfile(W/'v14_expected.rows',D);gx=np.fromfile(W/'v14_expected.feat','f4').reshape(-1,72);assert len(np.unique(a['f']))==len(a);idx={int(f)-1:i for i,f in enumerate(a['f'])};ref=OriginalV14();Z=ref.static(1,a['pop'],a['mask'],gx)
 pa=np.array([np.r_[v13.byid[int(f)-1]['p'],v13.byid[int(f)-1]['o'][[6,17]]] if pop!=3 else [-1]*4 for f,pop in zip(a['f'],a['pop'])],'i4');O=ref.batch(1,a,pa,Z);Y=np.column_stack([a['valid'],a['y']]);shadow=np.column_stack([ref.r['shadow'](a,pa[:,mode]) for mode in range(2)]);T=np.array([ref.targets(int(pop),int(mask),yy,oo) for pop,mask,yy,oo in zip(a['pop'],a['mask'],Y,O)])
 cnt=B('hg_aovl_v14_count',[P,I,I,I,I]);read=B('hg_aovl_v14_read',[P,I,I,I,I,I,L,P,P,P,P,P]);m=np.empty(7,'i8');x=np.empty(WIDTH,'f8');o=np.empty(POLICIES,'i4');y=np.empty(3,'i4');p=np.empty(4,'i4');tg=np.empty(TARGETS,'f8');static=final=labels=targets=shadowc=early=0;peers=np.zeros((3,3),'i8');seen=set()
 for b in range(3):
  for s in range(2):
   for t in [-2,-1,*[z for z in range(3) if z!=b]]:
    for ts in ([0] if t<0 else [0,1]):
     for k in range(cnt(h,b,s,t,ts)):
      args=(h,b,s,t,ts,k)
      if not read(*args,n-1,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg)):
       assert t>=-1;early+=1;continue
      d,fill,teacher,ready,pop,mask,month=map(int,m);assert month==1
      if d==n-1:assert fill==-1 and t==-2;continue
      j=idx[d];seen.add(d);assert pop==a['pop'][j] and mask==a['mask'][j] and fill==a['f'][j];exact(x,Z[j]);static+=WIDTH;exact(o,O[j]);exact(p,pa[j]);final+=POLICIES
      if teacher>=0:exact(y,Y[j]);labels+=3;exact(tg[:36],T[j]);targets+=36
      else:exact(y,np.full(3,-100000));assert np.isnan(tg[:36]).all()
      if ready>=0:np.testing.assert_allclose(tg[36:],shadow[j],rtol=1e-6,atol=1e-7);shadowc+=4
      else:assert np.isnan(tg[36:]).all()
      if t>=0:peers[t,b]+=1;assert ready>=0
      if t==-2:
       assert not read(*args,d-1,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg));assert read(*args,d,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg));assert np.all(o==-2) and np.all(p==-2) and np.all(y==-100000) and np.isnan(tg).all();early+=3
       if teacher>=0:assert read(*args,teacher,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg));assert np.isnan(tg).all();early+=1
       if ready>=0:assert read(*args,ready,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg));assert np.isnan(tg[36:]).all();early+=1
      else:assert not read(*args,ready,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg));early+=1
 assert seen==set(idx);assert all(peers[t,b]>0 for t,b in edges);assert len(v14.byid)==len(a)
 np.savez_compressed(W/'v14_fixture_capture.npz',a=a,geo=gx,parent=pa)
 return dict(status='PASS',population_counts=[int((a['pop']==k).sum()) for k in range(4)],strict_new=int(((a['pop']==3)&(a['valid']>0)).sum()),static_coordinates=static,final_coordinates=final,label_coordinates=labels,target_coordinates=targets,shadow_coordinates=shadowc,early_rejections=early,peer_counts={f'{t}->{b}':int(peers[t,b]) for t,b in edges},source_trigger_counts=[int(((a['pop']==3)&((a['mask']&(1<<k))!=0)).sum()) for k in range(12)],fit_called=False,scope='Recorded January V14 native recipient replay; original cold-start parent policy only')

"""V12 native recipient test on original recorded January prefix.
Independent source executables produce exact geometry and path labels.
"""
import numpy as np,subprocess,json
from v12_source import WIDTH,NAMES
from v9_source import ROW
from v11_event_source import E

def verify(g,l):
 globals().update(g);globals().update(l)
 cap=np.load(W/'v11_event_fixture_capture.npz');r=cap['r'];e=cap['e'];ng=cap['ng'];eg=cap['eg'];r.tofile(W/'v12_native_rows.bin');e.tofile(W/'v12_event_rows.bin');args=[str(W/'v12_native_rows.bin'),str(W/'v12_event_rows.bin'),str(W/'quotes.bin')]
 subprocess.run([str(W/'v12_scan_original'),*args,str(W/'v12_expected')],check=True);subprocess.run([str(W/'v12_labels_original'),*args,str(W/'v12_labels')],check=True)
 n_dc=np.fromfile(W/'v12_expected.native','f4').reshape(-1,2,80);e_dc=np.fromfile(W/'v12_expected.event','f4').reshape(-1,2,80);n_l=np.fromfile(W/'v12_labels.native','i4').reshape(-1,12);e_l=np.fromfile(W/'v12_labels.event','i4').reshape(-1,12);groups=np.r_[np.zeros(len(r),'i4'),e['reason']];dc=np.concatenate([n_dc,e_dc]);features=np.concatenate([ng,eg]);expected=v12.static(1,groups,dc,features);f_all=np.r_[r['f'],e['f']];assert len(np.unique(f_all))==len(f_all);ids={int(f)-1:i for i,f in enumerate(f_all)};label=np.column_stack([np.r_[r['valid'],e['valid']],np.concatenate([r['y'],e['y']]),np.concatenate([n_l,e_l])]);teacher=np.searchsorted(q['t'],q['t'][f_all]+32000,'left')
 ec=B('hg_aovl_v11_event_count',[P,I,I,I,I]);er=B('hg_aovl_v12_event',[P,I,I,I,I,I,L,P,P,P,P]);pr=B('hg_aovl_v12_probe',[P,I,L,P,P,P,P]);dr=B('hg_aovl_v12_decision',[P,I,I,I,L,P,P,P,P]);lr=B('hg_aovl_v12_lane',[P,I,I,I,I,I,L,P,P,P,P]);old_e=B('hg_aovl_v11_event_read',[P,I,I,I,I,I,L,P,P,P,P,P]);old_p=B('hg_aovl_v11_event_native_probe',[P,I,L,P,P,P,P]);old_d=B('hg_aovl_v11_event_frame_decision',[P,I,I,I,L,P,P,P,P]);old_l=B('hg_aovl_v11_event_frame_lane',[P,I,I,I,I,I,L,P,P,P,P]);pcount=B('hg_aovl_r2_probe_count',[P]);m=np.zeros(5,'i8');x=np.zeros(WIDTH,'f8');o=np.zeros(28,'i4');y=np.zeros(15,'i4');om=np.zeros(6,'i8');ox=np.zeros(131,'f8');nx=np.zeros(64,'f4');ny=np.zeros(2,'i4');op=np.zeros(14,'i4');of=np.zeros(14,'i4');static=final=labels=early=frames=probes=events=0;peers=np.zeros((3,3),'i8');ref={}
 et=B('hg_aovl_v12_event_targets',[P,I,I,I,I,I,L,P]);pt=B('hg_aovl_v12_probe_targets',[P,I,L,P]);lt=B('hg_aovl_v12_lane_targets',[P,I,I,I,I,I,L,P]);tg=np.zeros(46,'f8');tc=0;target_early=0
 def targetcheck(fun,args,d,cut,parent):
  nonlocal tc,target_early
  j=ids[d];ok=teacher[j]<cut
  assert bool(fun(*args,cut,ptr(tg)))==ok
  if ok:exact(tg,v12.targets(parent,label[j]));tc+=46;assert not fun(*args,int(teacher[j]),ptr(tg));target_early+=1
 def compare(d,cut,parent):
  nonlocal static,final,labels
  j=ids[d];assert m[0]==d and m[3]==groups[j] and m[4]==1;exact(x,expected[j]);static+=WIDTH
  if cut>=f_all[j]:assert m[1]==f_all[j];exact(o,np.repeat(parent[[5,8]],14));final+=28
  else:assert m[1]==-1;exact(o,np.full(28,-2))
  if teacher[j]<cut:
   assert m[2]==teacher[j];exact(y,label[j]);labels+=15
  else:assert m[2]==-1;exact(y,np.full(15,-100000))
  ref[d]=(x.copy(),o.copy(),y.copy())
 for b in range(3):
  for s in range(2):
   for t in [-2,-1,*[v for v in range(3) if v!=b]]:
    for ts in ([0] if t<0 else [0,1]):
     for k in range(ec(h,b,s,t,ts)):
      args=(h,b,s,t,ts,k);ok=old_e(*args,n-1,ptr(om),ptr(ox),ptr(ny),ptr(op),ptr(of));assert er(*args,n-1,ptr(m),ptr(x),ptr(o),ptr(y))==ok
      if not ok:continue
      d=int(om[0]);assert d in ids;compare(d,n-1,of);targetcheck(et,args,d,n-1,of);events+=1
      if t>=0:peers[t,b]+=1
      cutoff=d-1 if t==-2 else int(om[4]);assert not er(*args,cutoff,ptr(m),ptr(x),ptr(o),ptr(y));early+=1
      if t==-2:
       assert er(*args,d,ptr(m),ptr(x),ptr(o),ptr(y));compare(d,d,of);early+=2
 for k in range(pcount(h)):
  if not old_p(h,k,n-1,ptr(om),ptr(nx),ptr(op),ptr(of)):continue
  d=int(om[0]);assert d in ids;assert pr(h,k,n-1,ptr(m),ptr(x),ptr(o),ptr(y));compare(d,n-1,of);targetcheck(pt,(h,k),d,n-1,of);probes+=1
  assert pr(h,k,d,ptr(m),ptr(x),ptr(o),ptr(y));compare(d,d,of);assert not pr(h,k,d-1,ptr(m),ptr(x),ptr(o),ptr(y));early+=3
 for b in range(3):
  for s in range(2):
   for i,d in enumerate(f0-1):
    args=(h,b,s,i);assert old_d(*args,n-1,ptr(om),ptr(nx),ptr(op),ptr(of));assert om[2] in (1,2);assert dr(*args,n-1,ptr(m),ptr(x),ptr(o),ptr(y));compare(int(d),n-1,of);frames+=1;assert not dr(*args,int(d)-1,ptr(m),ptr(x),ptr(o),ptr(y));early+=1
   for t in [-1,*[v for v in range(3) if v!=b]]:
    for ts in ([0] if t<0 else [0,1]):
     for i in range(lane_count(h,b,s,t,ts)):
      args=(h,b,s,t,ts,i);ok=old_l(*args,n-1,ptr(om),ptr(nx),ptr(op),ptr(of));assert lr(*args,n-1,ptr(m),ptr(x),ptr(o),ptr(y))==ok
      if not ok:continue
      compare(int(om[0]),n-1,of);targetcheck(lt,args,int(om[0]),n-1,of);frames+=1
 assert all(peers[t,b]>0 for t,b in edges);assert len(v12.rows)==len(f_all);assert len(ref)==len(f_all)
 np.savez_compressed(W/'v12_fixture_capture.npz',r=r,e=e,dc=dc,features=features,group=groups,label=label)
 return dict(native_canonical=len(r),independent_event_rows=len(e),recipient_event_rows=events,native_probe_rows=probes,frame_recipient_rows=frames,static_checks=static,final_checks=final,matured_label_coordinate_checks=labels,early_rejections=early,peer_counts={f'{t}->{b}':int(peers[t,b]) for t,b in edges},target_coordinate_checks=tc,target_early_rejections=target_early,matured_callback_rows=sum(a['label'] is not None for a in v12.rows.values()),source_population_disjoint=True,fit_called=False,scope='January recorded quotes and original cold-start parent fallback; R57–R68 later-month inference not exercised by this replay')

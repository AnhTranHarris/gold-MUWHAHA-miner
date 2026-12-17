"""Independent V11 event/native union, received cutoff and recipient parity."""
import numpy as np, subprocess, json
from v11_event_source import E
from v9_source import ROW
def verify(g,l):
 globals().update(g);globals().update(l)
 cap=np.load(W/'v11_fixture_capture.npz');r=cap['r'];r.tofile(W/'v11_event_rows.bin');subprocess.run([str(W/'v11_events_original'),str(W/'v11_event_rows.bin'),str(W/'quotes.bin'),str(W/'v11_event_expected')],check=True)
 eg=np.fromfile(W/'v11_event_expected.features','f4').reshape(-1,60);ng=np.fromfile(W/'v11_event_expected.native','f4').reshape(-1,60);e=np.fromfile(W/'v11_event_expected.events',E);assert len(ng)==len(r) and len(eg)==len(e);assert not np.intersect1d(r['f'],e['f']).size
 S=ev11.static(1,e['reason'],eg);rn={int(z):i for i,z in enumerate(r['f'])};en={int(z):i for i,z in enumerate(e['f'])};count=B('hg_aovl_v11_event_count',[P,I,I,I,I]);rd=B('hg_aovl_v11_event_read',[P,I,I,I,I,I,L,P,P,P,P,P]);npread=B('hg_aovl_v11_event_native_probe',[P,I,L,P,P,P,P]);m=np.zeros(6,'i8');x=np.zeros(131,'f8');y=np.zeros(2,'i4');a=np.zeros(14,'i4');f=np.zeros(14,'i4');nm=np.zeros(3,'i8');nx=np.zeros(64,'f4');ready=np.searchsorted(q['t'],e['t']+30000,'right');teacher=np.maximum(ready,np.searchsorted(q['t'],e['t']+32000,'left'));ref={};early=paths=static=final=0;peers=np.zeros((3,3),'i8');pending=0
 for b in range(3):
  for side in range(2):
   for t in [-2,-1,*[j for j in range(3) if j!=b]]:
    for ts in ([0] if t<0 else [0,1]):
     c=count(h,b,side,t,ts);seen=set()
     for k in range(c):
      if not rd(h,b,side,t,ts,k,n-1,ptr(m),ptr(x),ptr(y),ptr(a),ptr(f)):continue
      d,fill,reason,rr,tt,v=map(int,m);assert fill==d+1 or fill==-1;assert not d in seen;seen.add(d)
      if fill<0:assert d==n-1 and t==-2;pending+=1;continue
      j=en[fill];assert reason==e['reason'][j];np.testing.assert_allclose(x,S[j],rtol=1e-6,atol=1e-7,equal_nan=True);static+=131;exact(a,np.full(14,-1));exact(f,np.full(14,-1));final+=28
      if rr>=0:assert rr==ready[j] and v==e['valid'][j];exact(y,e['y'][j]);paths+=1
      else:assert ready[j]>=n;exact(y,np.full(2,-100000))
      if t==-2:
       assert not rd(h,b,side,t,ts,k,d-1,ptr(m),ptr(x),ptr(y),ptr(a),ptr(f));assert rd(h,b,side,t,ts,k,d,ptr(m),ptr(x),ptr(y),ptr(a),ptr(f));assert m[1]==-1 and m[3]==-1;exact(f,np.full(14,-2));exact(y,np.full(2,-100000));early+=2;ref[d]=(S[j,:64].astype('f4'),np.full(14,-1,'i4'),np.full(14,-1,'i4'),2)
      else:
       assert tt==teacher[j] and tt<n-1;assert not rd(h,b,side,t,ts,k,tt,ptr(m),ptr(x),ptr(y),ptr(a),ptr(f));early+=1
       if t>=0:peers[t,b]+=1
     if t==-2:assert len(seen)>=len(e) and len(seen)<=len(e)+1
     else:assert len(seen)==int((teacher<n-1).sum())
 print('V11 independent event recipient comparisons passed',len(e),paths,flush=True)
 probes=0
 for i in range(pcount(h)):
  assert pread(h,i,n-1,ptr(pm),ptr(rr_buf:=np.zeros(234,'f4')),ptr(py),ptr(pmeta));d,fill,k,rd0=map(int,pm)
  if fill<0:continue
  j=rn[fill];assert npread(h,i,fill,ptr(nm),ptr(nx),ptr(a),ptr(f));assert tuple(nm)==(d,fill,1);exact(nx,np.r_[ng[j],1,0,0,0]);exp=np.repeat(cap['parent'][j,[4,9]],7).astype('i4');exact(f,exp);ref[d]=(nx.copy(),a.copy(),f.copy(),1);assert npread(h,i,d,ptr(nm),ptr(nx),ptr(a),ptr(f));assert nm[1]==-1;exact(f,np.full(14,-2));assert not npread(h,i,d-1,ptr(nm),ptr(nx),ptr(a),ptr(f));early+=2;probes+=1
 print('V11 native/event disjoint clock parity passed',len(r),probes,flush=True)
 frames=0;origins=np.zeros(3,'i8');fd=B('hg_aovl_v11_event_frame_decision',[P,I,I,I,L,P,P,P,P]);fl=B('hg_aovl_v11_event_frame_lane',[P,I,I,I,I,I,L,P,P,P,P])
 def check_frame(d):
  nonlocal frames
  expected=ref.get(d,(np.zeros(64,'f4'),np.full(14,-2),np.full(14,-2),0));assert int(nm[0])==d and nm[2]==expected[3],(d,nm,expected[3]);exact(nx,expected[0]);exact(a,expected[1]);exact(f,expected[2]);origins[nm[2]]+=1;frames+=1
 for b in range(3):
  for side in range(2):
   for i,d in enumerate(f0-1):
    assert fd(h,b,side,i,int(d+1),ptr(nm),ptr(nx),ptr(a),ptr(f));check_frame(int(d));assert not fd(h,b,side,i,int(d-1),ptr(nm),ptr(nx),ptr(a),ptr(f));early+=1
   for t in [-1,*[j for j in range(3) if j!=b]]:
    for ts in ([0] if t<0 else [0,1]):
     for i in range(lane_count(h,b,side,t,ts)):
      item=read(b,side,t,ts,i,n-1)
      if item is None:continue
      m0,_=item;d=int(f0[int(m0[0]//2)]-1);assert fl(h,b,side,t,ts,i,n-1,ptr(nm),ptr(nx),ptr(a),ptr(f));check_frame(d);assert not fl(h,b,side,t,ts,i,int(max(m0[5],m0[10])),ptr(nm),ptr(nx),ptr(a),ptr(f));early+=1
 assert all(peers[t,b]>0 for t,b in edges);np.savez_compressed(W/'v11_event_fixture_capture.npz',r=r,e=e,ng=ng,eg=eg)
 return dict(native_canonical=len(r),native_probe_rows=probes,independent_event_rows=len(e),event_static_checks=static,event_policy_checks=final,matured_path_reads=paths,frame_recipient_rows=frames,frame_origin_counts=origins.tolist(),early_rejections=early,unfilled_boundary_recipient_rows=pending,peer_counts={f'{t}->{b}':int(peers[t,b]) for t,b in edges},fit_called=False,scope='R50–R56 independent clock and January fallback union; actual execution unchanged')

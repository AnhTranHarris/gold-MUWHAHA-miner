import ctypes as C,numpy as np,subprocess
# Use the cumulative replay's source-aligned rows and already-verified parent data.
def verify(g,l):
 globals().update(g);globals().update(l)
 row8=row7.copy();row8['valid']=valid[:,1];row8['y']=horizon[:,:,1];row8.tofile(W/'v8_rows.bin');subprocess.run([str(W/'v8_scan_original'),str(W/'v8_rows.bin'),str(W/'quotes.bin'),str(W/'v8_expected')],check=True);geo8=np.fromfile(W/'v8_expected.feat','f4').reshape(-1,72);stress=np.fromfile(W/'v8_expected.stress','i4').reshape(-1,3,3)
 v7by=np.zeros((len(allrows),410),'f8');v7by[idx7]=vgot;v7fin=np.zeros((len(allrows),96),'f4');v7fin[idx7]=vfinal;ref8=v8.calculate(1,prev,v7by,geo8)
 rd=B('hg_aovl_v8_decision',[P,I,I,I,L,P]);rl=B('hg_aovl_v8_lane',[P,I,I,I,I,I,L,P]);rp=B('hg_aovl_v8_probe',[P,I,L,P]);fd=B('hg_aovl_v8_final_decision',[P,I,I,I,L,P]);fl=B('hg_aovl_v8_final_lane',[P,I,I,I,I,I,L,P]);fp=B('hg_aovl_v8_final_probe',[P,I,L,P]);sd=B('hg_aovl_v8_stress_decision',[P,I,I,I,L,P,P]);sl=B('hg_aovl_v8_stress_lane',[P,I,I,I,I,I,L,P,P]);sp=B('hg_aovl_v8_stress_probe',[P,I,L,P,P]);buf=np.zeros(520,'f8');fb=np.zeros(96,'f4');sm=np.zeros((3,2),'i8');sy=np.zeros((3,3),'i4');got8=[];idx8=[];final8=[];peer8=np.zeros((3,3),'i8');early8=0;stresschecks=0;stress_mature=0;stress_early=0
 def get8(fn,fnf,fns,args,k,c,fc,decision):
  nonlocal stresschecks,stress_mature,stress_early
  assert fn(h,*args,c,ptr(buf));assert fnf(h,*args,fc,ptr(fb));got8.append(buf.copy());final8.append(fb.copy());idx8.append(k)
  assert fns(h,*args,n-1,ptr(sm),ptr(sy));f=int(allrows['f'][k]);d=f-1
  for t,delay in enumerate((100,250,500)):
   kf=max(f,int(np.searchsorted(q['t'],q['t'][d]+delay,'left')));w=int(np.searchsorted(q['t'],q['t'][kf]+30000,'right')) if kf<n else n
   assert sm[t,0]==(kf if kf<n else -1) and sm[t,1]==(w if w<n else -1),(k,t,sm,kf,w)
   if w<n:exact(sy[t],stress[k,t]);stress_mature+=1
   else:assert sy[t,0]==-1
   stresschecks+=1
  if decision:
   for t,delay in enumerate((100,250,500)):
    kf=max(f,int(np.searchsorted(q['t'],q['t'][d]+delay,'left')));w=int(np.searchsorted(q['t'],q['t'][kf]+30000,'right')) if kf<n else n
    assert fns(h,*args,min(n-1,w-1),ptr(sm),ptr(sy));assert sm[t,1]==-1 and sy[t,0]==-1;stress_early+=1
 for b in range(3):
  for side in range(2):
   for i,d in enumerate(f0-1):
    assert dec_read(h,b,side,i,int(d),ptr(Dout),ptr(Hout),ptr(Rout));k=int(Dout[0]);get8(rd,fd,sd,(b,side,i),ix[(int(f0[k]),0,k)],int(d),int(d+1),True);assert not rd(h,b,side,i,int(d)-1,ptr(buf));assert not fd(h,b,side,i,int(d),ptr(fb));early8+=2
   for t in [-1,*[z for z in range(3) if z!=b]]:
    for ts in ([0] if t<0 else [0,1]):
     for i in range(lane_count(h,b,side,t,ts)):
      item=read(b,side,t,ts,i,n-1)
      if item is None:continue
      m,_=item;k=int(m[0]//2);get8(rl,fl,sl,(b,side,t,ts,i),ix[(int(f0[k]),0,k)],n-1,n-1,False);cut=int(max(m[5],m[10]));assert not rl(h,b,side,t,ts,i,cut,ptr(buf));assert not fl(h,b,side,t,ts,i,cut,ptr(fb));assert not sl(h,b,side,t,ts,i,cut,ptr(sm),ptr(sy));early8+=3
      if t>=0:peer8[t,b]+=1
 for i in range(pcount(h)):
  assert pread(h,i,n-1,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));d,f,k,ready=map(int,pm)
  if f<0:continue
  get8(rp,fp,sp,(i,),ix[(f,k,-1)],n-1,f,True);assert not rp(h,i,d-1,ptr(buf));assert not fp(h,i,d,ptr(fb));early8+=2
 vg8=np.stack(got8);vf8=np.stack(final8);vr8=ref8[idx8];exact(vg8[:,:72],vr8[:,:72]);exact(vg8[:,211:283],vr8[:,211:283]);np.testing.assert_allclose(vg8[:,:424],vr8,rtol=1e-4,atol=3e-5);assert all(peer8[t,b]>0 for t,b in edges)
 expected8=vg8[:,424:].astype('f4').copy();expired=(allrows['t'][idx8]-allrows['decision_t'][idx8])>2000;expected8[expired,::4]=-1
 for k in range(24):
  if k%12<10:expected8[expired,k*4+1:k*4+4]=0
 exact(vf8,expected8);r8=C.CDLL(str(W/'v8_router.so')).aovl8_router_received;r8.argtypes=[P,P,P,I,P];r8.restype=I;e8=C.CDLL(str(W/'v8_experts.so')).aovl8_experts_received;e8.argtypes=[P,P,P,P,P,P,P,I,P];e8.restype=I;sample8=set(keys6[np.linspace(0,len(keys6)-1,32,dtype=int)])|set(keys6[(allrows['t'][keys6]-allrows['decision_t'][keys6])>2000]);count8=0
 for k in sorted(sample8):
  d=int(allrows['f'][k])-1;hist=unique[allrows['f'][unique]<=d];j=np.r_[hist,k];r=np.zeros(len(j),dt);r['dt']=allrows['decision_t'][j];r['t']=allrows['t'][j];r['t'][-1]=r['dt'][-1];r['f']=allrows['f'][j];r['p']=prev[j,443:455];r['g']=prev[j,455:460];r['valid']=valid5[j,1]&(r['t']+32000<=q['t'][d]);r['valid'][-1]=0;r['y']=horizon[j,:,1];r['y'][~r['valid'].astype(bool)]=0;x=np.ascontiguousarray(geo8[j]);exp=np.zeros(96,'f4')
  for mode in (0,1):
   off=211*mode;h8=np.ascontiguousarray(ref8[j,off+187:off+199],'f4');parents=[outpack(np.vstack((v7fin[hist,4*(12*mode+i):4*(12*mode+i)+4],v7by[k,314+4*(12*mode+i):314+4*(12*mode+i)+4]))) for i in (3,0,1,6)];y8=exp[48*mode:48*mode+48];assert r8(ptr(r),ptr(h8),ptr(parents[0]),len(r),ptr(y8));assert e8(ptr(r),ptr(h8),ptr(x),*[ptr(v) for v in parents],len(r),ptr(y8[24:]));base=parents[0][-1];side=int(base['side'])
   for a in (0,1):
    sc=ref8[k,off+203+a];y8[32+4*a:36+4*a]=[-1,0,0,0] if side<0 else [1-side if sc>0 else side,sc,0,0];y8[40+4*a:44+4*a]=list(base)
  np.testing.assert_allclose(vg8[idx8.index(k),424:],exp,rtol=1e-4,atol=3e-5);exact(vg8[idx8.index(k),424::4],exp[::4]);count8+=1
 monthly=0;sample=keys6[:min(32,len(keys6))];sides=np.arange(len(sample))%2
 for mode in (0,1):
  for m in range(2,10):
   x=ref8[sample,211*mode:211*mode+187].astype('f4');expected=v8.fit['pred'](x,sides,v8.H[mode,m]);actual=v8.heads(x,sides,v8.H[mode,m]);exact(expected,actual);monthly+=expected.size
 result8=dict(rows=len(vg8),event_geometry_checks=len(vg8)*72,static_coordinate_checks=len(vg8)*424,final_admission_checks=vf8.size,independent_router_prefixes=count8,stress_recipient_checks=stresschecks,stress_mature=stress_mature,stress_early=stress_early,early=early8,prior_month_head_fixture_checks=monthly,peer_counts={f'{t}->{b}':int(peer8[t,b]) for t,b in edges},max_abs=float(np.max(np.abs(vg8[:,:424]-vr8))),fit_called=False,market_scope='January recorded quotes; prior-month heads source fixture only');print('v8 recipient and stress verification passed',flush=True);return result8

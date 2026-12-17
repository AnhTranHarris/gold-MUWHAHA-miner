from pathlib import Path
p=Path('run_native.py');s=p.read_text().replace("MODE=sys.argv[1];", "MODE=sys.argv[1]; ENABLE_TRANSITION=MODE=='v5transition'; MODE='v5' if ENABLE_TRANSITION else MODE;")
i=s.index("lib=C.CDLL(");s=s[:i]+'''if ENABLE_TRANSITION:
 from v5_transition_source import OriginalTransition
 tr=OriginalTransition(W/'original_v5');TRCB=C.CFUNCTYPE(I,P,L,L,P,I,P)
 @TRCB
 def tr_cb(raw,dt,tt,x,k,out):
  try:arr(out,'f8',163)[:]=tr.calculate(arr(raw,'f8',30).reshape(1,30),[dt],[tt],arr(x,'f4',105).reshape(1,105),k)[0];return 1
  except BaseException:errors.append(traceback.format_exc());return 0

'''+s[i:];s=s.replace("if ENABLE_V5:assert B('hg_aovl_v5_bind',[P,V5CB])(h,v5_cb)","if ENABLE_V5:assert B('hg_aovl_v5_bind',[P,V5CB])(h,v5_cb)\n if ENABLE_TRANSITION:assert B('hg_aovl_transition_bind',[P,TRCB])(h,tr_cb)")
i=s.index(" (W/(MODE+'_receipt.json'))");s=s[:i]+'''  if ENABLE_TRANSITION:
   rd=B('hg_aovl_transition_decision',[P,I,I,I,I,L,P,P,P]);rl=B('hg_aovl_transition_lane',[P,I,I,I,I,I,I,L,P,P,P]);rp=B('hg_aovl_transition_probe',[P,I,I,L,P,P,P]);tm=np.zeros(6,'i8');tx=np.zeros(163,'f8');ty=np.zeros(12,'i4');orig=np.ascontiguousarray(allrows['f'],'i4');orig.tofile(W/'transition_origins.bin');report={}
   for clock in range(3):
    subprocess.run([str(W/'transition_original'),str(W/'quotes.bin'),str(W/'transition_origins.bin'),str(W/'transition_expected.bin'),str(clock)],check=True);a=np.fromfile(W/'transition_expected.bin',tr.dtype);assert len(a)==len(orig);sel=np.flatnonzero(a['ready']);exp=tr.calculate(raw5[sel],allrows['decision_t'][sel],a['decision'][sel],a['x'][sel],clock);ex={int(k):j for j,k in enumerate(sel)};tot=filled=mature=early=expired=0;pred=[];ref=[];peer=np.zeros((3,3),'i8')
    def check(fn,args,k,cut):
     global tot,filled,mature,early,expired
     assert fn(h,*args,clock,cut,ptr(tm),ptr(tx),ptr(ty));tot+=1;z=a[k];d=int(orig[k])-1;assert tm[0]==d
     if z['ready']:
      f=int(z['ordinal']);t=f-1;assert tm[1]==t and tm[2]==f and tm[3]<0;pred.append(tx.copy());ref.append(exp[ex[k]]);filled+=1
      w=int(np.searchsorted(q['t'],q['t'][f]+30000,'right'));w15=int(np.searchsorted(q['t'],q['t'][f]+15000,'right'))
      if w<cut:assert tm[5]==w;exact(ty,np.r_[z['y'].ravel(),z['strict15'],z['strict30']]);mature+=1
      else:assert tm[5]==-1
      # earlier cutoffs only when recipient lane already existed; decision/probe always accessible
      if fn is rd or fn is rp:
       assert fn(h,*args,clock,d,ptr(tm),ptr(tx),ptr(ty));assert np.all(tm[1:]==-1) and np.isnan(tx).all();early+=1
       assert fn(h,*args,clock,t,ptr(tm),ptr(tx),ptr(ty));assert tm[1]==t and tm[2]==-1 and tm[5]==-1;early+=1
       if w<n and fn(h,*args,clock,w,ptr(tm),ptr(tx),ptr(ty)):assert tm[5]==-1;early+=1
     else:
      assert tm[2]<0 and tm[5]<0
      if tm[3]>=0:expired+=1
    for b in range(3):
     for side in range(2):
      for i,d in enumerate(f0-1):
       assert dec_read(h,b,side,i,int(d),ptr(Dout),ptr(Hout),ptr(Rout));k=int(Dout[0]);check(rd,(b,side,i),ix[(int(f0[k]),0,k)],n-1)
      for t in [-1,*[z for z in range(3) if z!=b]]:
       for ts in ([0] if t<0 else [0,1]):
        for i in range(lane_count(h,b,side,t,ts)):
         item=read(b,side,t,ts,i,n-1)
         if item is None:continue
         m,_=item;k=int(m[0]//2);check(rl,(b,side,t,ts,i),ix[(int(f0[k]),0,k)],n-1)
         if t>=0:peer[t,b]+=1
    for i in range(pcount(h)):
     assert pread(h,i,n-1,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));d,f,k,ready=map(int,pm)
     if f>=0:check(rp,(i,),ix[(f,k,-1)],n-1)
    got=np.stack(pred);want=np.stack(ref);exact(got[:,:135],want[:,:135]);np.testing.assert_allclose(got[:,135:],want[:,135:],rtol=6e-5,atol=1e-5);exact(got[:,139:147:2],want[:,139:147:2]);exact(got[:,147:],want[:,147:]);assert all(peer[t,b]>0 for t,b in edges);report[tr.clocks[clock]]=dict(rows=tot,filled=filled,mature=mature,expiry=expired,early_checks=early,feature_checks=filled*135,score_checks=filled*28,peer_counts={f'{t}->{b}':int(peer[t,b]) for t,b in edges},max_abs=float(np.max(np.abs(got-want))));print(tr.clocks[clock],'passed',flush=True)
   result['v5_transition']=report;MODE='v5transition'
'''+s[i:];p.write_text(s)

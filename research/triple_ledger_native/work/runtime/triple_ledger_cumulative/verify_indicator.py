"""Native exact variant slices and original RANGE05 quote-path / archived-R64 cohort parity."""
import numpy as np,ctypes as C

def verify(g,l):
 globals().update(g);globals().update(l)
 # LN independent original scanner results from the unchanged pinned quote window.
 D=lambda n:np.dtype([('t','i8'),('fill','i8'),('x','f4',(n,)),('p','f4',(8,))]);a=np.fromfile(W/'ln15_score.bin',D(320));b=np.fromfile(W/'ln16_score.bin',D(416));z=np.fromfile(W/'ln_r1_probe.bin',np.dtype([('t','i8'),('fill','i8'),('s','f4',(360,)),('g','f4',(112,))]));assert len(a)==len(b)==len(z);np.testing.assert_array_equal(a['t'],b['t']);np.testing.assert_array_equal(a['t'],z['t'])
 d=B('hg_indicator_descriptor',[I,P]);nd=B('hg_indicator_count',[])();m=np.zeros(5,'i8');v=[];cover=[np.zeros(i,'i4') for i in [320,416,360,112]]
 for i in range(nd):
  assert d(i,ptr(m));bank,kind,offset,width,horizon=map(int,m);cover[bank][offset:offset+width]+=1;v.append(m.copy())
 assert all((c==1).all() for c in cover)
 np.save(W/'indicator_variants.npy',np.array(v))
 direct=B('hg_indicator_read',[P,I,I,L,P,P,I]);peer=B('hg_indicator_recipient',[P,I,I,I,I,I,I,L,P,P,I]);bulk=B('hg_indicator_recipient_all',[P,I,I,I,I,I,L,P,P,I]);batch=np.zeros(1208,'f4');rread=B('hg_range05_read',[P,I,L,P,P]);rpeer=B('hg_range05_recipient',[P,I,I,I,I,I,L,P,P]);lnread=B('hg3_ln_source_frame',[P,I,L,P,P,P]);meta=np.zeros(18,'i8');x=np.zeros(1208,'f4');pr=np.zeros(26,'f8');outv=np.zeros(32,'f4');rout=np.zeros(142,'f4');rm=np.zeros(15,'i8');expected=[];mt=[];coord=0;reject=0
 rlib=C.CDLL(str(W/'indicator_original_range05.so'));rlib.path.argtypes=[P,P,P,I,P];rlib.bilateral.argtypes=[P,P,P,I,P,I,P];gap=np.ascontiguousarray(np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')],'i4');ds=np.ascontiguousarray(f0-1,'i4');rp=np.empty((len(ds),70),'f4');rb=np.empty((len(ds),72),'f4');rlib.path(ptr(q),ptr(gap),ptr(ds),len(ds),ptr(rp));rlib.bilateral(ptr(q),ptr(gap),ptr(r64f),len(r64f),ptr(ds),len(ds),ptr(rb));r=np.column_stack((rp,rb));rangechecks=0
 for k,f1 in enumerate(f0):
  assert lnread(h,k,int(f1)-1,ptr(meta),ptr(x),ptr(pr));ix=np.searchsorted(a['t'],meta[1]);assert a['t'][ix]==meta[1];e=[a['x'][ix],b['x'][ix],z['s'][ix],z['g'][ix]];expected.append(e);mt.append(meta[:4].copy())
  for i,(bank,kind,o,w,hor) in enumerate(v):
   assert direct(h,k,i,int(f1)-1,ptr(meta),ptr(outv),len(outv));assert np.array_equal(outv[:w],e[bank][o:o+w]);coord+=w
   assert not direct(h,k,i,int(f1)-2,ptr(meta),ptr(outv),len(outv));assert not direct(h,k,i,int(f1)-1,ptr(meta),ptr(outv),int(w)-1);reject+=2
  assert rread(h,k,int(f1)-1,ptr(rm),ptr(rout));assert rm[0]==f1-1;assert np.array_equal(rout,r[k]);rangechecks+=142;assert not rread(h,k,int(f1)-2,ptr(rm),ptr(rout));reject+=1
 lm=np.zeros(14,'i8');hh=np.zeros(300,'f8');pp=np.zeros(24,'f8');rr=np.zeros(134,'f4');edges=np.zeros((3,3),'i8');own=np.zeros((3,2),'i8');peercoord=0;pairreject=0
 for r0 in range(3):
  for rs in range(2):
   for t in [-1,*[b0 for b0 in range(3) if b0!=r0]]:
    for ts in ([0] if t<0 else [0,1]):
     for k in range(lane_count(h,r0,rs,t,ts)):
      args=(h,r0,rs,t,ts,k)
      if not lane_read(*args,n-1,ptr(lm),ptr(hh),ptr(pp),ptr(rr)):continue
      j=int(lm[0]//2);cut=int(max(lm[5],lm[10]));e=expected[j]
      assert bulk(*args,n-1,ptr(meta),ptr(batch),len(batch));assert np.array_equal(meta[4:],lm);assert np.array_equal(batch,np.concatenate([e[b][o:o+w] for b,kind,o,w,hor in v]));peercoord+=1208
      assert not bulk(*args,cut,ptr(meta),ptr(batch),len(batch));pairreject+=1
      # Exercise every individual variant through each book/side/edge on first valid record.
      if (t<0 and own[r0,rs]==0) or (t>=0 and edges[t,r0]==0):
       for i,(bank,kind,o,w,hor) in enumerate(v):
        assert peer(*args,i,n-1,ptr(meta),ptr(outv),len(outv));assert np.array_equal(meta[4:],lm) and np.array_equal(outv[:w],e[bank][o:o+w]);assert not peer(*args,i,cut,ptr(meta),ptr(outv),len(outv));pairreject+=1
      assert rpeer(*args,n-1,ptr(rm),ptr(rout));np.testing.assert_array_equal(rm[1:],lm);assert np.array_equal(rout,r[j]);rangechecks+=142;assert not rpeer(*args,cut,ptr(rm),ptr(rout));pairreject+=1
      if t<0:own[r0,rs]+=1
      else:edges[t,r0]+=1
 assert (own>0).all() and all(edges[t,r0]>0 for t in range(3) for r0 in range(3) if t!=r0)
 return dict(status='PASS',variant_count=nd,bank_widths=[320,416,360,112],entry_coordinates=coord,recipient_coordinates=peercoord,range05_coordinates=rangechecks,range05_reference_fills=len(r64f),own=own.tolist(),peer=edges.tolist(),causal_capacity_rejections=reject+pairreject,scope='Exact original LN variant coordinate bindings; original RANGE05 path and bilateral source formulas evaluated at native recipient decisions with archived R64 prior-fill reference population. No full RANGE05 original landmark deltas, matured cohort books or fitted policy claims.')

"""Verify the explicit archived V16 proposal-union input, received data and reciprocal reads."""
import numpy as np,subprocess
from v16_source import OriginalV16,WIDTH,POLICIES,TARGETS,NAMES

def verify(g,l):
 globals().update(g);globals().update(l);from v16_source import WIDTH,POLICIES,TARGETS,NAMES
 native=os.environ.get('V16_NATIVE_UNION')=='1'
 if native:
  # Independent batch reconstruction of all nine original stream rules from received predecessor outputs.
  src=[{} for _ in range(9)]
  for d,r in v12.rows.items():
   for mode,k in enumerate([8,19]):
    if r['out'][k]>=0:src[mode][d]=int(r['out'][k])
  for d,r in v13.byid.items():
   if r['pop']==2:
    for mode,k in enumerate([0,17]):
     if r['o'][k]>=0:src[3+mode][d]=int(r['o'][k])
  for d,r in v14.byid.items():
   for mode,k in enumerate([1,8]):
    if r['p'][mode]<0 and r['o'][k]>=0:src[5+mode][d]=int(r['o'][k])
  for d,r in v15.byid.items():
   for mode,k in enumerate([11,14]):
    if r['o'][k]>=0 and r['o'][k]!=r['p'][mode]:src[7+mode][d]=int(r['o'][k])
  pcount=B('hg_aovl_r2_probe_count',[P]);pread=B('hg_aovl_r2_probe_read',[P,I,L,P,P,P,P]);v4read=B('hg_aovl_v4_probe',[P,I,L,P]);pm=np.empty(4,'i8');px=np.empty(234,'f4');py=np.empty(24,'f4');pmeta=np.empty(2,'i4');buf=np.empty(329,'f4');pp={}
  for k in range(pcount(h)):
   assert pread(h,k,n-1,ptr(pm),ptr(px),ptr(py),ptr(pmeta));d=int(pm[0]);f=int(pm[1]);ifill=f>=0 and f==d+1 and f<n
   if not ifill or d in pp:continue
   assert v4read(h,k,n-1,ptr(buf));pp[d]=(int(buf[325]),bool(buf[328]>=.5))
  dd=np.array(sorted(pp),'i4');sd=np.array([pp[d][0] for d in dd],'i4');elig=np.array([pp[d][1] for d in dd],bool);selected,_,_=v4.schedule(q['t'][dd+1],q['t'][dd],q['t'][dd+1],elig);src[2]={int(d):int(s) for d,s in zip(dd[selected],sd[selected])}
  ds=np.array(sorted(set().union(*(set(x) for x in src))),'i4');a={'f':ds+1,'mask':np.zeros((len(ds),2),'i4'),'p':np.full((len(ds),2),-1,'i1'),'dt':q['t'][ds],'t':q['t'][ds+1]};indices={int(d):i for i,d in enumerate(ds)}
  for k,s in enumerate(src):
   for d,side in s.items():
    i=indices[d];a['mask'][i,side]|=1<<k
    if k<2:a['p'][i,k]=side
  source_counts=[len(s) for s in src];a['f'].tofile(W/'v16_live_f.bin');fpath='v16_live_f.bin'
 else:
  a={k:np.ascontiguousarray(v16_fixture[k]) for k in ('f','mask','p','dt','t')};source_counts=np.bincount(v16_fixture['receipt_source'],minlength=9).tolist();fpath='v16_fixture_f.bin'
 subprocess.run([str(W/'v16_scan_original'),str(W/'quotes.bin'),str(W/fpath),str(W/'v16_expected.x'),str(W/'v16_expected.y'),str(n)],check=True)
 a['x']=np.fromfile(W/'v16_expected.x','f4').reshape(-1,140);a['y']=np.fromfile(W/'v16_expected.y','i4').reshape(-1,5);ref=OriginalV16();Z=ref.static(1,a['x'],a['mask'],a['p']);O=ref.batch(1,a,Z);T=np.column_stack([ref.branch(1,a,Z,mode) for mode in range(2)]);idx={int(f)-1:i for i,f in enumerate(a['f'])}
 if not native:
  for mode in range(2):
   for file,names,offset in [('decisions',NAMES[:11],0),('policy_decisions',NAMES[11:],11)]:
    with np.load(W/'original_v16'/f'{file}_{mode}_1.npz') as z:
     assert np.array_equal(z['f'][:len(Z)],a['f'])
     for i,name in enumerate(names):
      out=np.where(np.unpackbits(z[name+'_chosen'])[:len(Z)],np.unpackbits(z[name+'_sell'])[:len(Z)],-1).astype('i1');exact(O[:,mode*16+offset+i],out)
 cnt=B('hg_aovl_v16_count',[P,I,I,I,I]);read=B('hg_aovl_v16_read',[P,I,I,I,I,I,L,P,P,P,P,P]);m=np.empty(8,'i8');x=np.empty(WIDTH,'f8');o=np.empty(POLICIES,'i4');y=np.empty(5,'i4');p=np.empty(2,'i4');tg=np.empty(TARGETS,'f8');static=final=labels=targets=early=0;peers=np.zeros((3,3),'i8');seen=set();ym=set();cm=set()
 for b in range(3):
  for s in range(2):
   for t in [-2,-1,*[z for z in range(3) if z!=b]]:
    for ts in ([0] if t<0 else [0,1]):
     for k in range(cnt(h,b,s,t,ts)):
      args=(h,b,s,t,ts,k)
      if not read(*args,n-1,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg)):
       assert t>=-1;early+=1;continue
      d,fill,teacher,ready,m0,m1,month,_=map(int,m);j=idx[d];seen.add(d);assert month==1 and fill==a['f'][j];exact([m0,m1],a['mask'][j]);np.testing.assert_allclose(x,Z[j],rtol=2e-6,atol=2e-6);static+=WIDTH;exact(o,O[j]);exact(p,a['p'][j]);final+=POLICIES
      if teacher>=0:exact(y,a['y'][j]);labels+=5;ym.add(j)
      else:assert np.all(y==np.iinfo('i4').min)
      if ready>=0:exact(tg,T[j]);targets+=TARGETS;cm.add(j)
      else:assert np.isnan(tg).all()
      if t>=0:peers[t,b]+=1;assert ready>=0
      if t==-2:
       assert not read(*args,d-1,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg));assert not read(*args,d,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg));assert read(*args,fill,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg));assert np.all(y==np.iinfo('i4').min) and np.isnan(tg).all();early+=3
       if teacher>=0:assert read(*args,teacher,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg));assert np.all(y==np.iinfo('i4').min);early+=1
       if ready>=0:assert read(*args,ready,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg));assert np.isnan(tg).all();early+=1
      else:assert not read(*args,ready,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg));early+=1
 assert seen==set(idx);assert all(peers[t,b]>0 for t,b in edges);assert len(v16.rows)==len(a['f']);receipts=0
 if not native:
  for i,s,v,val,e in zip(v16_fixture['receipt_i'],v16_fixture['receipt_side'],v16_fixture['receipt_v'],v16_fixture['receipt_y'],v16_fixture['receipt_e']):
   if i not in ym:continue
   exact(a['y'][i,0],v)
   if v:exact(a['y'][i,1+s],val);assert e<0 or e==a['y'][i,3+s]
   receipts+=1
 np.savez_compressed(W/('v16_live_capture.npz' if native else 'v16_fixture_capture.npz'),**a)
 return dict(status='PASS',union_rows=len(a['f']),source_counts=source_counts,archived_receipt_checks=receipts,static_coordinates=static,final_coordinates=final,label_coordinates=labels,counter_coordinates=targets,early_rejections=early,matured_labels=len(ym),matured_branches=len(cm),peer_counts={f'{t}->{b}':int(peers[t,b]) for t,b in edges},fit_called=False,scope='Native V12/V4/V13/V14/V15 received accepted/changed offer union; January cold-start; evidence only' if native else 'Exact archived proposal-union January replay; January cold-start')

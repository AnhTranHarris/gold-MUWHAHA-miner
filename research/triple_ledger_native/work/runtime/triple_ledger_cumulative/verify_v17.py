"""Native source prefix: independent source scanners, parent archive, six lanes and branch clocks."""
import numpy as np,subprocess
from v17_source import OriginalV17,D,WIDTH,POLICIES,TARGETS

def verify(g,l):
 globals().update(g);globals().update(l);from v17_source import OriginalV17,D,WIDTH,POLICIES,TARGETS
 subprocess.run([str(W/'v13_scan_original'),str(W/'v12_native_rows.bin'),str(W/'v12_event_rows.bin'),str(W/'quotes.bin'),str(W/'v17_trans'),str(n)],check=True)
 subprocess.run([str(W/'v14_scan_original'),str(W/'v17_trans.rows'),str(W/'quotes.bin'),str(W/'v17_rows'),str(n)],check=True)
 subprocess.run([str(W/'v15_topology_original'),str(W/'v17_rows.rows'),str(W/'quotes.bin'),str(W/'v17_expected.top')],check=True)
 subprocess.run([str(W/'v17_regime_original'),str(W/'v17_rows.rows'),str(W/'quotes.bin'),str(W/'v17_expected.reg')],check=True)
 rows=np.fromfile(W/'v17_rows.rows',D);geo=np.fromfile(W/'v17_rows.feat','f4').reshape(-1,72);top=np.fromfile(W/'v17_expected.top','f4').reshape(-1,84);reg=np.fromfile(W/'v17_expected.reg','f4').reshape(-1,84);N=len(rows);assert len(np.unique(rows['f']))==N
 # The archived V17 full-population ordinal vector is an independent membership control.
 import zipfile,io
 src=Path('/mnt/data/AOVL30_v17_full_population_structural_research.zip');z=zipfile.ZipFile(src);ar=np.load(io.BytesIO(z.read('AOVL30_v17/decisions_0_1.npz')));af=ar['f'];assert np.array_equal(af[af<n],rows['f'])
 p17=np.full((N,2),-1,'i4');pa=np.load(W/'v16_archive_union_fixture.npz');idx=np.searchsorted(rows['f'],pa['f']);assert np.array_equal(rows['f'][idx],pa['f']);p17[idx]=pa['p']
 a=dict(dt=rows['dt'].copy(),t=rows['t'].copy(),f=rows['f'].copy(),p=p17,y=np.column_stack([rows['valid'],rows['y']]).astype('i4'),pop=rows['pop'].copy(),x=np.column_stack([geo,top]));ref=OriginalV17();Z=ref.static(1,geo,top,reg,a['pop']);O=ref.batch(1,a,Z);T=np.column_stack([ref.branch(1,a,Z,mode) for mode in range(2)]);assert np.array_equal(T[:,5],O[:,5]) and np.array_equal(T[:,11],O[:,22]);
 cnt=B('hg_aovl_v17_count',[P,I,I,I,I]);read=B('hg_aovl_v17_read',[P,I,I,I,I,I,L,P,P,P,P,P]);m=np.empty(8,'i8');x=np.empty(WIDTH,'f8');o=np.empty(POLICIES,'i4');y=np.empty(3,'i4');p=np.empty(2,'i4');tg=np.empty(TARGETS,'f8');static=final=labels=targets=early=0;peers=np.zeros((3,3),'i8');seen=set();mature=set();ix={int(f):i for i,f in enumerate(rows['f'])}
 for b in range(3):
  for s in range(2):
   for t in [-2,-1,*[v for v in range(3) if v!=b]]:
    for ts in ([0] if t<0 else [0,1]):
     for k in range(cnt(h,b,s,t,ts)):
      args=(h,b,s,t,ts,k)
      if not read(*args,n-1,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg)):
       assert t>=-1;early+=1;continue
      d,f,teacher,ready,pop,mask,month,_=map(int,m);j=ix[f];seen.add(f);assert month==1 and f==d+1 and pop==rows['pop'][j] and mask==rows['mask'][j]
      # Raw features exact; float matrix-vector vs batch Fourier terms tolerate rounding only.
      exact(x[:240],Z[j,:240]);np.testing.assert_allclose(x[240:],Z[j,240:],rtol=3e-5,atol=3e-6);static+=WIDTH;exact(p,p17[j]);exact(o,O[j]);final+=POLICIES
      if teacher>=0:exact(y,a['y'][j]);labels+=3
      else:assert np.all(y==-100000)
      if ready>=0:exact(tg,T[j]);targets+=TARGETS;mature.add(f)
      else:assert np.isnan(tg).all()
      if t>=0:peers[t,b]+=1;assert ready>=0
      if t==-2:
       assert not read(*args,d,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg));early+=1
       if teacher>=0:
        assert read(*args,teacher,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg));assert np.all(y==-100000);early+=1
       if ready>=0:
        assert read(*args,ready,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg));assert np.isnan(tg).all();early+=1
      else:assert not read(*args,ready,ptr(m),ptr(x),ptr(o),ptr(y),ptr(p),ptr(tg));early+=1
 assert seen==set(ix) and all(peers[t,b]>0 for t,b in edges)
 from v17_fit_contract import received_inputs
 fits=[z for b in range(3) for s in range(2) for z in received_inputs(ref,read,cnt,h,b,s,n-1,q,ptr)]
 (W/'v17_fit_contract_receipt.json').write_text(json.dumps(dict(status='PASS',contracts=fits,coordinates=sum(r['coordinates'] for r in fits),fit_called=False,scope='Original modeled source books, from maturity-gated native recipient reads; no new book-specific fit'),indent=2)+'\n')
 np.savez_compressed(W/'v17_fixture_capture.npz',rows=rows,geo=geo,top=top,reg=reg,parent=p17,branch_matured=np.array(sorted(mature),'i4'))
 return dict(status='PASS',population_counts=[int((rows['pop']==k).sum()) for k in range(4)],rows=N,archive_ordinal_exact=True,parent_archive_exact=True,static_coordinates=static,final_coordinates=final,label_coordinates=labels,branch_coordinates=targets,early_rejections=early,matured_branches=len(mature),peer_counts={f'{t}->{b}':int(peers[t,b]) for t,b in edges},fit_called=False,scope='Recorded January prefix; source native V14 full population, V16 parent union, V17 original 6-window features, all 34 policy variants and strict maturity. No live authority.')

"""Compare native delivered morphology and policies to original batch memory and router."""
import numpy as np,subprocess,json
from v18_source import OriginalV18,WIDTH,POLICIES,TARGETS,ROOT
from v17_source import OriginalV17

def batch(r,m,rows,x,g,p):
 from v18_source import WIDTH
 dt=rows['dt'].copy();t=rows['t'].copy();Y=np.column_stack([rows['valid'],rows['y']]).astype('i4');X=r.features(x,g,dt,rows['pop'].copy());keys=r.keys(x,g[:,156:240],dt,rows['pop'].copy());z,sc,qual=r.frozen(m,X);probe=np.empty((len(dt),6),'f4');receipt=np.zeros(2,'i8');ptr=lambda a:a.ctypes.data;r.pro.probes(len(dt),*[ptr(a) for a in (dt,t,Y,keys,probe,receipt)]);ps=np.column_stack([probe[:,:4],.65*probe[:,2]+.35*sc[:,4]]).astype('f4');ev=np.zeros((len(dt),2,5,6),'f4');out=[];co=[];coh_receipts=[]
 for mode in (0,1):
  b=p[:,mode].astype('i1');o=[r.r['apply'](b,sc[:,k],r.th[mode,m][j]) for j,k in enumerate((0,0,1,2,3,4))];o.append(np.where(b>=0,(sc[:,4]<0).astype('i1'),-1) if m>1 else b.copy());i=np.flatnonzero(b>=0);args=[np.ascontiguousarray(a[i]) for a in (dt,t,b,Y,keys,sc[:,4])]
  for v in range(5):
   k=np.empty(len(i),'i1');e=np.empty((len(i),6),'f4');rc=np.zeros(3,'i8');r.coh.run_cohort(len(i),*[ptr(a) for a in args],v,ptr(k),ptr(e),ptr(rc));a=b.copy();a[i]=k;o.append(a);ev[i,mode,v]=e;coh_receipts.append(rc.tolist())
  o.extend(r.r['apply'](b,ps[:,j],r.pth[mode,m][j]) for j in range(5));direct=g[:,1202+76*mode:1216+76*mode].reshape(-1,7,2);comp=np.stack([r.composite(d,q,pr,ss) for d,q,pr,ss in zip(direct,qual,probe,ps)]);co.append(comp.reshape(len(dt),42));
  for k,(j,um) in enumerate([(0,0),(1,0),(2,0),(2,1),(2,0),(2,1)]):
   a=b.copy() if r.fb[mode,m][k] else np.empty(len(dt),'i1');v=np.ascontiguousarray(comp[:,j]);
   if not r.fb[mode,m][k]:r.eng.route(len(dt),*[ptr(q) for q in (dt,t,b,v,r.cth[mode,m][k])],um,3,ptr(a))
   o.append(a)
  out.extend(o)
 Z=np.column_stack([x,X,z.reshape(len(dt),48),sc,qual,keys,probe,ps,ev.reshape(len(dt),60),*co]);assert Z.shape==(len(dt),WIDTH);return Z,np.column_stack(out),receipt.tolist(),coh_receipts

def verify(g,l):
 globals().update(g);globals().update(l);from v18_source import OriginalV18,WIDTH,POLICIES,TARGETS
 a=np.load(W/'v17_fixture_capture.npz');rows=a['rows'];ref=OriginalV18();v17=OriginalV17();parent=a['parent'];g=v17.static(1,a['geo'],a['top'],a['reg'],rows['pop']);subprocess.run([str(W/'v18_morph_original'),str(W/'v17_rows.rows'),str(W/'quotes.bin'),str(W/'v18_expected.x'),str(W/'v18_expected.y')],check=True);x=np.fromfile(W/'v18_expected.x','f4').reshape(-1,96);y0=np.fromfile(W/'v18_expected.y','f4').reshape(-1,24);Z,O,pro,coh=batch(ref,1,rows,x,g,parent);G=np.column_stack([rows['valid'],rows['y']]).astype('i4');ix={int(f):i for i,f in enumerate(rows['f'])};cnt=B('hg_aovl_v18_count',[P,I,I,I,I]);read=B('hg_aovl_v18_read',[P,I,I,I,I,I,L,P,P,P,P,P,P]);m=np.empty(6,'i8');x1=np.empty(WIDTH,'f8');o=np.empty(POLICIES,'i4');y=np.empty(TARGETS,'f4');g1=np.empty(3,'i4');p=np.empty(2,'i4');static=final=labels=early=fitcoords=0;peers=np.zeros((3,3),'i8');seen=set();contracts=[]
 for b in range(3):
  for s in range(2):
   fy=[];fg=[];fp=[];fx=[]
   for t in [-2,-1,*[v for v in range(3) if v!=b]]:
    for ts in ([0] if t<0 else [0,1]):
     for k in range(cnt(h,b,s,t,ts)):
      args=(h,b,s,t,ts,k);v=read(*args,n-1,ptr(m),ptr(x1),ptr(o),ptr(y),ptr(g1),ptr(p));
      if not v:early+=1;continue
      d,f,ready,pop,mask,month=map(int,m);j=ix[f];seen.add(f);assert f==d+1 and pop==rows['pop'][j] and mask==rows['mask'][j] and month==1;exact(x1[:96],Z[j,:96]);np.testing.assert_allclose(x1[96:],Z[j,96:],rtol=3e-5,atol=3e-6);static+=WIDTH;exact(o,O[j]);final+=POLICIES;exact(p,parent[j]);
      if ready>=0:
       exact(y,y0[j]);exact(g1,G[j]);labels+=TARGETS
       if t==-2 and G[j,0]>0 and rows['t'][j]-rows['dt'][j]<=2000 and rows['dt'][j]<rows['dt'][-1]-35000:fy.append(y.copy());fg.append(g1[1:].copy());fp.append(p.copy());fx.append(x1[96:438].copy())
      else:assert np.isnan(y).all() and np.all(g1==-100000)
      if t>=0:assert ready>=0;peers[t,b]+=1
      if t==-2:
       assert not read(*args,d,ptr(m),ptr(x1),ptr(o),ptr(y),ptr(g1),ptr(p));early+=1
       if ready>=0:assert read(*args,ready,ptr(m),ptr(x1),ptr(o),ptr(y),ptr(g1),ptr(p)) and np.isnan(y).all();early+=1
      else:assert not read(*args,ready,ptr(m),ptr(x1),ptr(o),ptr(y),ptr(g1),ptr(p));early+=1
   # Original masked neural training input contract, no fit: preserve original sampling seed and caps.
   fy=np.asarray(fy,'f4');fg=np.asarray(fg,'i4');fp=np.asarray(fp,'i1');fx=np.asarray(fx,'f4');rng=np.random.default_rng(180001);ii=rng.choice(len(fy),min(70000,len(fy)),replace=False);sel=np.flatnonzero((fp>=0).any(1));jj=rng.choice(sel,min(50000,len(sel)),replace=False);idx=np.unique(np.r_[ii,jj]);tar,mask=ref.r['targets'](fy[idx],fg[idx],fp[idx],s);assert tar.shape==mask.shape==(len(idx),24) and fx.shape==(len(fy),342);assert np.array_equal(mask[:,8],(fp[idx]==s).any(1)) and np.array_equal(mask[:,9],(fp[idx]>=0).any(1)&(fg[idx].max(1)>0));fitcoords+=tar.size+mask.size+fx[idx].size;contracts.append(dict(book=b,side=s,rows=len(idx),inputs=342,targets=24,fit_called=False))
 assert seen==set(ix) and all(peers[t,b]>0 for t,b in edges)
 np.savez_compressed(W/'v18_fixture_capture.npz',rows=rows,morph=x,labels=y0,parent=parent,geo=a['geo'],top=a['top'],reg=a['reg'])
 return dict(status='PASS',rows=len(rows),static_coordinates=static,final_coordinates=final,path_coordinates=labels,early_rejections=early,fit_input_coordinates=fitcoords,fit_contracts=contracts,peer_counts={f'{t}->{b}':int(peers[t,b]) for t,b in edges},original_cohort_receipts=coh,original_probe_receipt=pro,fit_called=False,scope='Recorded January prefix, exact source V17 population, native memory/morphology, all 46 variants; not new authority')

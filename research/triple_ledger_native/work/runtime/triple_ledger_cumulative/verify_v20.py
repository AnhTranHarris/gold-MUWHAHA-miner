"""Full received-stage geometry, source passage memory, routing and target checks."""
import numpy as np,subprocess,json,ctypes as C
from v20_source import OriginalV20,WIDTH,POLICIES,TARGETS,ROOT
from verify_v19 import S,route_all

def scalar_passage(q,origin):
 o=np.full(12,np.nan,'f4');n=len(q)
 for k,(ev,ms) in enumerate(((4,250),(12,1000),(48,3000))):
  cap=min(n-1,origin+ev);end=min(cap,int(np.searchsorted(q['t'],q['t'][origin]+ms,'left')));end=max(end,origin+1)
  if end<origin+ev and q['t'][end]<q['t'][origin]+ms:continue
  gap=np.any(np.diff(q['t'][origin:end+1])>2000)
  for margin in (0,1):
   y=0;dur=np.float32(1)
   for z in range(origin+1,end+1):
    if q['t'][z]>q['t'][origin]+ms:break
    if q['b'][z]-q['a'][origin]-2>margin*20:y=1
    elif q['b'][origin]-q['a'][z]-2>margin*20:y=2
    if y:dur=np.float32(q['t'][z]-q['t'][origin])/np.float32(ms);break
   o[4*k+2*margin:4*k+2*margin+2]=[-1 if gap else y,dur]
 return o

def january(parent,n):
 off=np.full((3,n,40),-1,'i4');pr=np.ones_like(off,'f4')
 for mode in (0,1):
  p=parent[:,mode];a=20*mode
  for j in list(range(5))+list(range(9,20)):off[0,:,a+j]=p
  for k in (1,2):off[k,:,a+5+(k-1)*2]=p;off[k,:,a+6+(k-1)*2]=p
  pr[:,:,a+10:a+12]=0;pr[0,p>=0,a+10:a+12]=1e6
 return off,pr

def verify(g,l):
 globals().update(g);globals().update(l)
 from v20_source import WIDTH,POLICIES,TARGETS
 from verify_v20 import S,route_all,scalar_passage,january
 a=np.load(W/'v19_fixture_capture.npz');rows=a['rows'];parent=a['parent'];nr=len(rows);subprocess.run([str(W/'v20_hazard_original'),str(W/'v17_rows.rows'),str(W/'quotes.bin'),str(W/'v20_expected')],check=True);subprocess.run([str(W/'v20_passage_original'),str(W/'v17_rows.rows'),str(W/'quotes.bin'),str(W/'v20_expected.pass')],check=True);z=np.stack([np.fromfile(W/f'v20_expected.{k}',S) for k in range(3)]);px=np.fromfile(W/'v20_expected.pass','f4').reshape(-1,104);assert z.shape==(3,nr) and px.shape==(nr,104);reg=np.load(W/'v17_fixture_capture.npz')['reg'];d=z['d'];el=z['eligible'];y0=np.stack([np.stack([x[name] for name in ('valid','b','s','delta1','delta5')],axis=1) for x in z]);X=z['x'];py=np.stack([scalar_passage(q,int(f-1)) for f in rows['f']]);off,priority=january(parent,nr);routed=route_all(d,q['t'],el,off,priority);ix={int(f-1):i for i,f in enumerate(rows['f'])};cnt=B('hg_aovl_v20_count',[P,I,I,I,I]);read=B('hg_aovl_v20_read',[P,I,I,I,I,I,L,P,P,P,P,P,P]);m=np.empty(9,'i8');x=np.empty(WIDTH,'f8');o=np.empty(80,'i4');pr=np.empty(40,'f4');y=np.empty(17,'f4');p=np.empty(2,'i4');features=admissions=targets=early=pass_coords=pass_targets=0;peers=np.zeros((3,3),'i8');seen=set();contracts=[];master=[]
 for b in range(3):
  for s in range(2):
   for t in [-2,-1,*[v for v in range(3) if v!=b]]:
    for ts in ([0] if t<0 else [0,1]):
     cap=cnt(h,b,s,t,ts);M=np.empty((cap,9),'i8');F=np.empty((cap,156),'f4');PX=np.empty((cap,104),'f4');O=np.empty((cap,80),'i4');Y=np.empty((cap,17),'f4');Pr=np.empty((cap,40),'f4');Ps=np.empty((cap,2),'i4');kept=0
     for k in range(cap):
      args=(h,b,s,t,ts,k);v=read(*args,n-1,ptr(m),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p));
      if not v:early+=1;continue
      M[kept]=m;F[kept]=x[:156];PX[kept]=x[354:458];O[kept]=o;Y[kept]=y;Pr[kept]=pr;Ps[kept]=p;kept+=1
      if t==-2:
       assert not read(*args,int(m[1]),ptr(m),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p));early+=1;ready=int(M[kept-1,4]);
       if ready>=0:assert read(*args,ready,ptr(m),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p)) and np.isnan(y).all();early+=1
      else:assert not read(*args,int(m[4]),ptr(m),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p));early+=1
     M=M[:kept];F=F[:kept];PX=PX[:kept];O=O[:kept];Y=Y[:kept];Pr=Pr[:kept];Ps=Ps[:kept];j=np.array([ix[int(v)] for v in M[:,0]],'i4');ks=M[:,3];mat=M[:,4]>=0;stage0=ks==0;label=mat&stage0
     np.testing.assert_array_equal(M[:,1],d[ks,j]);np.testing.assert_array_equal(M[:,2],d[ks,j]+1);np.testing.assert_array_equal(M[:,8],el[ks,j]);np.testing.assert_array_equal(Ps,parent[j]);np.testing.assert_array_equal(F[:,:72],X[ks,j]);np.testing.assert_array_equal(F[:,72:],reg[j]);np.testing.assert_array_equal(PX[stage0],px[j[stage0]]);assert np.isnan(PX[~stage0]).all();np.testing.assert_array_equal(O[:,:40],off[ks,j]);np.testing.assert_array_equal(Pr,priority[ks,j]);np.testing.assert_array_equal(O[:,40:],routed[ks,j]);np.testing.assert_array_equal(Y[mat,:5],y0[ks[mat],j[mat]]);np.testing.assert_array_equal(Y[label,5:],py[j[label]]);assert np.isnan(Y[~mat]).all() and np.isnan(Y[~stage0,5:]).all();features+=F.size;admissions+=O.size;targets+=Y[mat,:5].size;pass_coords+=PX[stage0].size;pass_targets+=Y[label,5:].size
     if t>=0:assert mat.all();peers[t,b]+=kept
     if t==-2:
      seen.update(zip(ks.tolist(),j.tolist()));
      if b==0 and s==0:master=[M,F,PX,O,Y,Pr,Ps]
      ref=OriginalV20();rng=np.random.default_rng(2001)
      for stage in (0,1,2):
       ii=np.flatnonzero(mat&(ks==stage)&(Y[:,0]>0)&(M[:,8]>0)&(q['t'][np.minimum(M[:,2],len(q)-1)]<q['t'][-1]-35000));jj=ii[(Ps[ii]>=0).any(1)];ii=np.unique(np.r_[rng.choice(ii,min(30000,len(ii)),False),rng.choice(jj,min(15000,len(jj)),False)]);tar=ref.r['targets'](Y[ii,1:3].astype('i4'),s);contracts.append(dict(book=b,side=s,stage=stage,rows=len(ii),targets=tar.size,inputs=F[ii].size,fit_called=False))
   print('V20 lane',b,s,'passed',flush=True)
 assert len(seen)==len(master[0]) and all(peers[t,b]>0 for t,b in edges)
 np.savez_compressed(W/'v20_fixture_capture.npz',rows=rows,parent=parent,stage=z,passage=px,reg=reg,metadata=master[0],features=master[1],pass_read=master[2],offers=master[3],targets=master[4],priority=master[5],p=master[6])
 return dict(status='PASS_JANUARY_RECEIVED',anchors=nr,stage_records=len(seen),features=features,passage_features=pass_coords,offer_admission_values=admissions,target_values=targets,passage_target_values=pass_targets,early_rejections=early,peer_counts={f'{t}->{b}':int(peers[t,b]) for t,b in edges},fitting_targets=contracts,fit_called=False,scope='January source hazard/passage geometry, all stage clocks, expiry and capacity; no fit or actual authority')

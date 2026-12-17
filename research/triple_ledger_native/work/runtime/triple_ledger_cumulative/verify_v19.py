"""Independent original scanner and router parity for all six recipient lanes."""
import numpy as np,subprocess,json,ctypes as C
from v19_source import OriginalV19,WIDTH,POLICIES,TARGETS,ROOT,MAIN,PAIR
S=np.dtype([('d','i4'),('f','i4'),('valid','i4'),('b','i4'),('s','i4'),('delta1','i4'),('delta5','i4'),('eligible','i4'),('x','f4',(72,))])

def route_all(d,t,el,off,pr):
 lib=C.CDLL(str(ROOT/'v19_router.so'));lib.route.argtypes=[C.c_int]+[C.c_void_p]*7;lib.route.restype=None
 out=np.full_like(off,-1);n=d.shape[1];p=lambda a:a.ctypes.data
 d=np.ascontiguousarray(d,'i4');t=np.ascontiguousarray(t,'i8');el=np.ascontiguousarray(el,'u1')
 for v in range(off.shape[-1]):
  a=np.ascontiguousarray(off[:,:,v],'i1');b=np.ascontiguousarray(pr[:,:,v],'f4');o=np.empty(n,'i1');k=np.empty(n,'i1');lib.route(n,*[p(x) for x in (d,t,a,el,b,o,k)]);idx=np.flatnonzero(o>=0);out[k[idx],idx,v]=o[idx];out[:,:,v][a==-2]=-2
 return out

def expected_january(parent,n):
 off=np.full((3,n,POLICIES),-1,'i4');pr=np.ones(off.shape,'f4')
 for mode in (0,1):
  p=parent[:,mode];base=mode*24
  for j in [0,1,2,3,4,5,12,13,14,15,16,21,22,23]:off[0,:,base+j]=p
  for k in (1,2):
   for j in range(3):off[k,:,base+6+(k-1)*3+j]=p
   for j in range(2):off[k,:,base+17+(k-1)*2+j]=p
  pr[0,p>=0,base+14:base+16]=1e6
 return off,pr

def verify(g,l):
 globals().update(g);globals().update(l)
 from v19_source import WIDTH,POLICIES,TARGETS
 from verify_v19 import S,route_all,expected_january
 a=np.load(W/'v18_fixture_capture.npz');rows=a['rows'];parent=a['parent'];nrow=len(rows);subprocess.run([str(W/'v19_stages_original'),str(W/'v17_rows.rows'),str(W/'quotes.bin'),str(W/'v19_expected')],check=True);z=[np.fromfile(W/f'v19_expected.{k}',S) for k in range(3)];assert all(len(x)==nrow for x in z);d=np.stack([x['d'] for x in z]);el=np.stack([x['eligible'] for x in z]);y0=np.stack([np.column_stack([x[name] for name in ('valid','b','s','delta1','delta5')]) for x in z]);X=np.stack([x['x'] for x in z]);off,priority=expected_january(parent,nrow);routed=route_all(d,q['t'],el,off,priority);ix={int(f-1):i for i,f in enumerate(rows['f'])};cnt=B('hg_aovl_v19_count',[P,I,I,I,I]);read=B('hg_aovl_v19_read',[P,I,I,I,I,I,L,P,P,P,P,P,P]);m=np.empty(9,'i8');x=np.empty(WIDTH,'f8');o=np.empty(POLICIES*2,'i4');pr=np.empty(POLICIES,'f4');y=np.empty(TARGETS,'i4');p=np.empty(2,'i4');features=admissions=targets=early=0;peers=np.zeros((3,3),'i8');seen=set();contract=[];master=[]
 for b in range(3):
  for s in range(2):
   for t in [-2,-1,*[v for v in range(3) if v!=b]]:
    for ts in ([0] if t<0 else [0,1]):
     cap=cnt(h,b,s,t,ts);M=np.empty((cap,9),'i8');F=np.empty((cap,72),'f4');O=np.empty((cap,96),'i4');Y=np.empty((cap,5),'i4');Pr=np.empty((cap,48),'f4');Ps=np.empty((cap,2),'i4');kept=0
     for k in range(cap):
      args=(h,b,s,t,ts,k);v=read(*args,n-1,ptr(m),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p));
      if not v:early+=1;continue
      M[kept]=m;F[kept]=x[:72];O[kept]=o;Y[kept]=y;Pr[kept]=pr;Ps[kept]=p;kept+=1
      if t==-2:
       assert not read(*args,int(m[1]),ptr(m),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p));early+=1
       # Past-cutoff test must not expose a teacher at its own maturity ordinal.
       ready=int(M[kept-1,4]);
       if ready>=0:assert read(*args,ready,ptr(m),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p)) and np.all(y==-100000);early+=1
      else:
       assert not read(*args,int(m[4]),ptr(m),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p));early+=1
     M=M[:kept];F=F[:kept];O=O[:kept];Y=Y[:kept];Pr=Pr[:kept];Ps=Ps[:kept];j=np.array([ix[int(a)] for a in M[:,0]],'i4');ks=M[:,3];mat=M[:,4]>=0
     np.testing.assert_array_equal(M[:,1],d[ks,j]);np.testing.assert_array_equal(M[:,2],d[ks,j]+1);np.testing.assert_array_equal(M[:,8],el[ks,j]);np.testing.assert_array_equal(M[:,5],rows['pop'][j]);np.testing.assert_array_equal(M[:,6],rows['mask'][j]);np.testing.assert_array_equal(Ps,parent[j]);np.testing.assert_array_equal(F,X[ks,j]);np.testing.assert_array_equal(O[:,:48],off[ks,j]);np.testing.assert_array_equal(Pr,priority[ks,j]);np.testing.assert_array_equal(O[:,48:],routed[ks,j]);np.testing.assert_array_equal(Y[mat],y0[ks[mat],j[mat]]);assert np.all(Y[~mat]==-100000)
     features+=F.size;admissions+=O.size;targets+=Y[mat].size
     if t>=0:assert mat.all();peers[t,b]+=kept
     if t==-2:
      seen.update(zip(ks.tolist(),j.tolist()));
      if b==0 and s==0:master=[M,F,O,Y,Pr,Ps]
      for stage in (0,1,2):
       ii=np.flatnonzero(mat&(ks==stage)&(Y[:,0]>0)&(M[:,8]>0)&(rows['dt'][j]<rows['dt'][-1]-35000));rg=np.random.default_rng(19000+100+stage);jj=ii[(Ps[ii]>=0).any(1)];ii=np.unique(np.r_[rg.choice(ii,min(42000,len(ii)),False),rg.choice(jj,min(28000,len(jj)),False)]);own=Y[ii,1+s];opp=Y[ii,2-s];sg=1-2*s;tar=np.column_stack([own>0,np.clip(own/100,-4,12),(own>0)&(opp<=0),own>opp,np.clip(sg*Y[ii,3]/200,-4,4),np.clip(sg*Y[ii,4]/200,-6,6),sg*Y[ii,3]>0,sg*Y[ii,4]>0]).astype('f4');contract.append(dict(book=b,side=s,stage=stage,rows=len(ii),target_coordinates=tar.size,selected_side=int((Ps[ii]==s).any(1).sum()),positive_virtual=int(((Ps[ii]>=0).any(1)&(Y[ii,1:3].max(1)>0)).sum()),fit_called=False))
   print('V19 lane',b,s,'passed',flush=True)
 assert len(seen)==len(master[0]) and all(peers[t,b]>0 for t,b in edges);assert all((k,j) in seen for k in range(3) for j in range(nrow) if z[k]['f'][j]<n and z[k]['d'][j]<n-1)
 np.savez_compressed(W/'v19_fixture_capture.npz',rows=rows,parent=parent,stage=np.stack(z),metadata=master[0],features=master[1],offers=master[2],targets=master[3],priority=master[4],p=master[5])
 return dict(status='PASS_JANUARY_RECEIVED',anchors=nrow,stage_records=len(seen),features=features,offer_admission_values=admissions,target_values=targets,early_rejections=early,peer_counts={f'{t}->{b}':int(peers[t,b]) for t,b in edges},fitting_targets=contract,fit_called=False,scope='January source clocks, geometry, maturity, cold-start routing; no frozen fit or actual authority; later-month delayed-correction calibration unresolved')

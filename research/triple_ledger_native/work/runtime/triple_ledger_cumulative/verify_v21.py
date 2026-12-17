"""Native V21 recipient replay: independent duration and renewal-state source comparators."""
import numpy as np,subprocess,json,ctypes as C
from v21_source import OriginalV21,WIDTH,POLICIES,TARGETS,ROOT
from verify_v19 import route_all

def january(parent,r131,stage):
 n=len(parent);off=np.full((3,n,38),-1,'i4');pr=np.ones_like(off,'f4')
 for mode in (0,1):
  p=parent[:,mode];base=19*mode
  for j in range(19):off[0,:,base+j]=p
  off[0,:,base+1]=r131[:,mode]
 return off,pr

def verify(g,l):
 globals().update(g);globals().update(l)
 from v21_source import OriginalV21,WIDTH,POLICIES,TARGETS
 from verify_v21 import january,route_all
 a=np.load(W/'v20_fixture_capture.npz');b=np.load(W/'v18_fixture_capture.npz');rows=a['rows'];par=a['parent'];nr=len(rows);stage=a['stage'];reg=a['reg'];morph=b['morph'];labels=b['labels'];d=stage['d'];el=stage['eligible'];r131=np.full((nr,2),-1,'i4');ix={int(f-1):i for i,f in enumerate(rows['f'])};M=a['metadata'];O=a['offers'];p0=M[:,3]==0;j0=np.array([ix[int(v)] for v in M[p0,0]]);r131[j0]=O[p0][:,[43,63]]
 subprocess.run([str(W/'v21_duration_original'),str(W/'v17_rows.rows'),str(W/'quotes.bin'),str(W/'v21_expected.duration')],check=True);subprocess.run([str(W/'v21_state_original'),str(W/'quotes.bin'),str(W/'v21_expected.states')],check=True);du=np.fromfile(W/'v21_expected.duration','f4').reshape(-1,60);state=np.fromfile(W/'v21_expected.states','u2');assert len(du)==nr and len(state)==n;ref=OriginalV21();basis=ref.r['xget']((du,reg,morph),slice(None));payload=ref.r['payload'](labels);off,priority=january(par,r131,stage);routed=route_all(d,q['t'],el,off,priority);dt=q['t'][rows['f']]-q['t'][rows['f']-1];mark=np.select([dt==0,dt<=25,dt<=100,dt<=250,dt<=1000],[0,1,2,3,4],5)*3+np.sign(q['b'][rows['f']]+q['a'][rows['f']]-q['b'][rows['f']-1]-q['a'][rows['f']-1])+1
 cnt=B('hg_aovl_v21_count',[P,I,I,I,I]);read=B('hg_aovl_v21_read',[P,I,I,I,I,I,L,P,P,P,P,P,P]);m=np.empty(9,'i8');x=np.empty(WIDTH,'f8');o=np.empty(76,'i4');pr=np.empty(38,'f4');y=np.empty(60,'f4');p=np.empty(2,'i4');features=admissions=targets=early=fitcoords=0;peers=np.zeros((3,3),'i8');seen=set();master=[];contracts=[]
 for b0 in range(3):
  for s in range(2):
   for t in [-2,-1,*[v for v in range(3) if v!=b0]]:
    for ts in ([0] if t<0 else [0,1]):
     cap=cnt(h,b0,s,t,ts);MM=np.empty((cap,9),'i8');F=np.empty((cap,WIDTH),'f8');OO=np.empty((cap,76),'i4');YY=np.empty((cap,60),'f4');Pr=np.empty((cap,38),'f4');Ps=np.empty((cap,2),'i4');kept=0
     for k in range(cap):
      args=(h,b0,s,t,ts,k);v=read(*args,n-1,ptr(m),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p));
      if not v:early+=1;continue
      MM[kept]=m;F[kept]=x;OO[kept]=o;YY[kept]=y;Pr[kept]=pr;Ps[kept]=p;kept+=1
      if t==-2:
       assert not read(*args,int(m[1]),ptr(m),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p));early+=1;ready=int(MM[kept-1,4]);
       if ready>=0:assert read(*args,ready,ptr(m),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p)) and np.isnan(y).all();early+=1
      else:assert not read(*args,int(m[4]),ptr(m),ptr(x),ptr(o),ptr(pr),ptr(y),ptr(p));early+=1
     MM=MM[:kept];F=F[:kept];OO=OO[:kept];YY=YY[:kept];Pr=Pr[:kept];Ps=Ps[:kept];j=np.array([ix[int(v)] for v in MM[:,0]],'i4');ks=MM[:,3];mat=MM[:,4]>=0;stage0=ks==0;label=mat&stage0;later=~stage0
     np.testing.assert_array_equal(MM[:,1],d[ks,j]);np.testing.assert_array_equal(MM[:,2],d[ks,j]+1);np.testing.assert_array_equal(MM[:,8],el[ks,j]);np.testing.assert_array_equal(Ps,par[j]);np.testing.assert_array_equal(F[stage0,:60],du[j[stage0]]);np.testing.assert_array_equal(F[stage0,60:144],reg[j[stage0]]);np.testing.assert_array_equal(F[stage0,144:240],morph[j[stage0]]);np.testing.assert_array_equal(F[stage0,240:406],basis[j[stage0]]);assert np.isnan(F[later,:542]).all();assert np.isnan(F[stage0,406:534]).all();assert np.all(F[stage0,534:542]==0) and np.all(F[:,542:590]==0);np.testing.assert_array_equal(F[:,590],state[MM[:,1]]);np.testing.assert_array_equal(OO[:,:38],off[ks,j]);np.testing.assert_array_equal(OO[:,38:],routed[ks,j]);assert np.all(Pr==1);np.testing.assert_array_equal(YY[label,:24],labels[j[label]]);np.testing.assert_array_equal(YY[label,24:56],payload[j[label]]);np.testing.assert_array_equal(YY[label,56],mark[j[label]]);np.testing.assert_array_equal(YY[mat,57:],np.column_stack([stage[ks[mat],j[mat]][v] for v in ('valid','b','s')]));assert np.isnan(YY[~mat]).all() and np.isnan(YY[later,:57]).all();features+=F.size;admissions+=OO.size;targets+=YY[mat].size
     if t>=0:assert mat.all();peers[t,b0]+=kept
     if t==-2:
      seen.update(zip(ks.tolist(),j.tolist()));
      if b0==0 and s==0:master=[MM,F,OO,YY,Ps]
      good=np.flatnonzero(label&(YY[:,57]>0)&(MM[:,8]>0)&(q['t'][MM[:,2]]<q['t'][-1]-35000));parentgood=good[(Ps[good]>=0).any(1)];rng=np.random.default_rng(21001);ii=np.unique(np.r_[rng.choice(good,min(28000,len(good)),False),rng.choice(parentgood,min(18000,len(parentgood)),False)]);from v21_source import BUY,SELL
      columns=BUY if s==0 else SELL;fitcoords+=F[ii,240:406][:,columns].size+YY[ii,24:56].size;contracts.append(dict(book=b0,side=s,strict_rows=len(ii),side_input_features=len(columns),paired_targets=32,fit_called=False))
   print('V21 lane',b0,s,'passed',flush=True)
 assert len(seen)==len(master[0]) and all(peers[t,b0]>0 for t,b0 in edges)
 np.savez_compressed(W/'v21_fixture_capture.npz',rows=rows,parent=par,r131=r131,duration=du,reg=reg,morph=morph,state=state,stage=stage,metadata=master[0],features=master[1],offers=master[2],targets=master[3],p=master[4])
 return dict(status='PASS_JANUARY_RECEIVED',anchors=nr,stage_records=len(seen),features=features,admissions=admissions,targets=targets,early_rejections=early,fitting_coordinates=fitcoords,peer_counts={f'{t}->{b0}':int(peers[t,b0]) for t,b0 in edges},fitting_contracts=contracts,fit_called=False,scope='Original January cold-start source model, recorded REAL quote causal clock, virtual source teacher only; R142 terminal parity deferred')

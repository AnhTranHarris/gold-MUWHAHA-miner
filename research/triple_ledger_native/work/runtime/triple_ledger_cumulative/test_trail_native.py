"""Replay protected V5 trail modes, frozen predicted-side prefix (not retrospective WHATIF).
Compare independent observer / mode-4 replay with predecessor, exact cash, native recipient visibility.
"""
import pathlib, os, sys, ctypes as C, json, hashlib, numpy as np
W=pathlib.Path(__file__).resolve().parent;D=W/'original_plerci';os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
s=(W/'run_native.py').read_text();exec(compile(s[:s.index('MODE=sys.argv[1]')],str(W/'run_native.py'),'exec'))
from original_plerci.native_trail_bridge import DT
from original_plerci.transport_callback import make
PARENT=pathlib.Path(os.environ.get('TL_PARENT_ENGINE',str(W.parent/'TL_PLERCI_CANDIDATE/engine_aovl_source_state_research.so')))
assert PARENT.exists()
new=C.CDLL(str(W/'engine_aovl.so'));old=C.CDLL(str(PARENT));F=C.c_double;L=C.c_int64
RELEASE=C.CFUNCTYPE(I,C.POINTER(F),I,I)
window=np.ascontiguousarray(np.loadtxt(D/'session_windows_2026.csv',delimiter=',',skiprows=1,dtype='i8'))
prior=D/'trail_trajectory_prior.bin';assert sha(prior)==json.loads((D/'trail_prior_receipt.json').read_text())['model_sha256']
def B(lib,name,args,ret=I):a=getattr(lib,name);a.argtypes=args;a.restype=ret;return a
def config(lib,month,capital,lev,q,f,z,e,entry,mode,shadow):
 N=len(f);xp=np.zeros((1,5),'f4');scores=np.zeros((N//2,14),'f4');th=np.zeros(2,'f8');s0=z['chosen'][:N//2]
 B(lib,'configure_governor',[I,P,I],None)(2,ptr(window),len(window));B(lib,'configure_watchdog',[I],None)(1);B(lib,'configure_leverage',[F],None)(float(lev));B(lib,'configure_hold',[P,P,P,P,I],None)(*[ptr(z[k]) for k in ['h7off','h7act','h7trend','h7pred']],3);B(lib,'configure_chain',[P],None)(ptr(e['chain']));B(lib,'configure_capital',[P,P,I],None)(ptr(e['ep']),ptr(xp),1)
 B(lib,'configure_cliff',[P,P,P,I,I],None)(None,None,None,0,0)
 cbfn,counts0,err,sup=make(month,None,None,lambda v:None)
 cb=RELEASE(cbfn) if month>=3 and sup['models'] else None
 B(lib,'configure_release',[I,I,I,I,I,P],None)(-1,-1,-1,0,2,C.cast(cb,P) if cb else None)
 B(lib,'hg_trail_set_variant',[I,F],None)(7 if month>=3 else 4,float(e['weight']));assert B(lib,'hg_trail_load_prior',[C.c_char_p])(os.fsencode(prior)) if month>=3 else True
 assert B(lib,'hg_trail_configure',[I,P,I,P,I,C.c_char_p])(mode,ptr(entry),N,ptr(shadow) if shadow is not None else None,len(shadow) if shadow is not None else 0,None)
 st=np.array([capital*100]*3+[0,0,capital*100,1e20,1e20,0,0,0],'f8');out=np.zeros((N,17),'i8');out[:,1:5]=-1;diag=np.zeros(36,'i8')
 begin=B(lib,'hg_event_begin',[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*4+[F,F,F,I,I,I],P)
 h=begin(ptr(q),len(q),len(q),ptr(f),ptr(z['s'][:N]),N,*[ptr(z[k]) for k in ['off7','j7','ch7','off9','j9','score9','pred9','mask9']],2,0,1,ptr(st),ptr(out),ptr(diag),*[ptr(e[k]) for k in ['off','j','kind','p']],0.,float(e['weight']),float(e['buffer']),13,1,int(f[0]));assert h
 assert B(lib,'cap31_init',[P,I,I,P,P,P,P])(h,0,0,ptr(scores),ptr(s0),None,ptr(th))
 for fn in ('dl41_enable','hg42_enable','hg3_enable'):assert B(lib,fn,[P])(h)
 assert B(lib,'hg_aovl_bind',[P,H,O,G,R,RL])(h,history,oracle,grade,R(),RL());assert B(lib,'hg_hft_lifecycle_enable',[P])(h);assert B(lib,'hg_plerci_enable',[P])(h)
 return h,(st,out,diag,xp,scores,th,s0,cb,err,counts0,sup,entry,shadow)
def run(lib,h,keep,n):
 st,out,diag,*_=keep;assert B(lib,'hg_event_advance',[P,I])(h,n),errors;assert B(lib,'hg_event_finish',[P])(h) and B(lib,'hg_event_read',[P,P,P,P])(h,ptr(st),ptr(out),ptr(diag));assert not keep[8],keep[8]
 stat=B(lib,'hg_event_stat',[P,I,I],L);ss=[stat(h,0,i) for i in range(24)];hs=[stat(h,1,i) for i in range(8)];gov=[stat(h,2,i) for i in range(2)];wd=stat(h,3,0);N=B(lib,'hg_event_episode_count',[P])(h);ep=np.zeros(N,DT)
 if N:assert B(lib,'hg_event_episodes',[P,P,I])(h,ptr(ep),N)
 return (st.copy(),out.copy(),diag.copy(),np.array(ss),np.array(hs),np.array(gov),wd,ep)
def exact_run(a,b):
 for x,y in zip(a[:-1],b[:-1]):np.testing.assert_array_equal(x,y)
 # ctypes layout contains padding; compare semantic fields, not padding.
 assert len(a[-1])==len(b[-1]);
 for k in DT.names:np.testing.assert_array_equal(a[-1][k],b[-1][k])
def validate(h,lib,result,shadow,q,f,side,month,capital):
 st,o,d,ss,hs,gov,wd,ep=result;n=len(q);m=np.zeros(24,'i8');v=np.zeros(128,'f8');cnt=B(lib,'hg_trail_received_count',[P]);read=B(lib,'hg_trail_received_read',[P,I,L,P,P]);peer=B(lib,'hg_trail_received_recipient',[P,I,I,I,I,I,I,L,P,P]);lc=B(lib,'hg_aovl_lane_count',[P,I,I,I,I]);lr=B(lib,'hg_aovl_lane_read',[P,I,I,I,I,I,L,P,P,P,P]);kinds=np.zeros(8,'i8');byid={};records={};early=0;unread=0;commits={};menus={};lookup={(int(r['i']),int(r['group'])):r for r in shadow};a_lookup={(int(r['i']),int(r['group'])):r for r in ep};
 def cash(id,j):return int(q['b'][j])-int(q['a'][f[id]])-2 if side[id]==0 else int(q['b'][f[id]])-int(q['a'][j])-2
 def verify_episode(a,b,x):
  for index,key in [(1,'i'),(2,'f'),(3,'s'),(4,'group'),(5,'anchor'),(9,'units'),(10,'end'),(11,'request'),(12,'request_time'),(14,'mark'),(15,'net'),(16,'peak'),(17,'minmark'),(18,'giveback'),(19,'research_trigger')]:assert int(a[index])==int(x[key]),(index,a,x)
  np.testing.assert_array_equal(b[:40],x['ctx']['x'].astype('f8'))
 for k in range(cnt(h)):
  if not read(h,k,n-1,ptr(m),ptr(v)):unread+=1;continue
  a=m.copy();b=v.copy();kind,id,fill,sd,group,anchor,event,ready,ms,units,end,req,req_ms,act,mark,net,peak,minmark,giveback,trig,width,var,mode,aux=map(int,a)
  assert f[id]==fill and side[id]==sd and fill<=anchor<=event<=ready<n-1 and q['t'][ready]==ms and units>0 and 0<=group<36 and mode==4 and var==(4 if month==2 else 7);assert not read(h,k,ready,ptr(m),ptr(v));early+=1
  assert np.isfinite(b[:width]).all()
  if kind in (0,1):
   verify_episode(a,b,(a_lookup if kind==0 else lookup)[id,group]);assert event==end and q['t'][ready-1]>=q['t'][end]+1000 and width==110 and net==cash(id,end)
   assert np.isin(b[70:75],[0,1]).all() and np.isin(b[105:110],[0,1]).all();assert end<ready
  if kind==2:
   verify_episode(a,b,a_lookup[id,group]);x=lookup[id,group];assert anchor==x['anchor'] and event==max(end,x['end']) and b[46]==net-int(x['net']);assert q['t'][ready-1]>=max(q['t'][end],x['time'])+1000
  if kind==3:assert anchor==event and mark==cash(id,event) and width==45
  if kind==4:
   assert anchor==event and 0<=act<5 and mark==cash(id,event);menus.setdefault((id,event),[]).append((a,b))
   if aux==1:
    assert width==80;ww=b[62:65];assert ((ww>=0)&(ww<=1)).all();np.testing.assert_allclose(b[65:68],ww*b[56:59]+(1-ww)*b[59:62],rtol=0,atol=1e-10);assert abs(b[68]-(min(b[65]+b[70]*b[66],b[67])-b[71]-b[72]))<1e-9
   else:assert width==86
  if kind==5:assert b[40]==cash(id,event) and b[40]<=b[41] and o[id,2]==event
  if kind==6:assert 0<=act<5 and b[40]<mark;commits[id,event]=(act,b[40]);assert width==42
  if kind==7:assert end==event and o[id,14]==1 and (o[id,6] or o[id,7])
  kinds[kind]+=1;records[k]=(a,b);byid.setdefault(id,[]).append(k)
 for key,menu in menus.items():
  assert len(menu)==5 and [int(a[13]) for a,b in menu]==list(range(5))
  valid=[(int(a[13]),b[69] if a[23] else b[77]) for a,b in menu if b[77 if a[23] else 81]]
  # Only original qualifying actions can commit, with final last qualifying action.
  if key in commits:assert valid and valid[-1][0]==commits[key][0],(key,valid,commits[key])
  else:assert not valid,(key,valid)
 assert kinds[0]<=ss[0] and kinds[1]<=ss[1] and kinds[2]<=ss[3] and kinds[4]<=5*ss[4] and kinds[5]<=ss[5] and kinds[6]<=ss[7]
 assert kinds[0]>0 and kinds[1]>0 and kinds[4]>0 and kinds[3]>0
 edges=np.zeros((3,3),'i8');own=np.zeros((3,2),'i8');lm=np.zeros(14,'i8');hist=np.zeros(300,'f8');paths=np.zeros(24,'f8');r1=np.zeros(134,'f4');pm=np.zeros(38,'i8')
 for r in range(3):
  for rs in range(2):
   for t in [-1,*[j for j in range(3) if j!=r]]:
    for ts in ([0] if t<0 else [0,1]):
     for lane in range(lc(h,r,rs,t,ts)):
      args=(h,r,rs,t,ts,lane)
      if not lr(*args,n-1,ptr(lm),ptr(hist),ptr(paths),ptr(r1)):continue
      for i in byid.get(int(lm[0]),[]):
       a,b=records[i];assert peer(*args,i,n-1,ptr(pm),ptr(v));np.testing.assert_array_equal(pm[:24],a);np.testing.assert_array_equal(pm[24:],lm);np.testing.assert_array_equal(v,b);assert not peer(*args,i,int(max(lm[5],lm[10],a[7])),ptr(pm),ptr(v));early+=1
       if t<0:own[r,rs]+=1
       else:edges[t,r]+=1
 assert (own>0).all() and all(edges[t,r]>0 for t in range(3) for r in range(3) if r!=t)
 ids=np.where(o[:,14])[0];assert np.array_equal(o[ids,5],o[ids,16]*np.array([cash(i,o[i,1]) for i in ids]));assert sum(o[:,5])==round(st[0]-capital*100)
 return dict(kinds=kinds.tolist(),unread_at_final_frontier=unread,own=own.tolist(),edges=edges.tolist(),premature_rejections=early,original_stats=ss.tolist(),watchdog_requests=int(wd),governor_stats=gov.tolist(),net_cents=int(sum(o[:,5])),closed=int(d[1]),scope='active original V5 trailing variants with original R03 session and ladder; frozen predicted-side R99 prefix; reciprocal evidence, not refit')
results=[]
for month in map(int,sys.argv[1:] or [2,3]):
 q=np.fromfile(W.parent/'work_route/raw'/f'month{month:02}.bin',QT,count=35116);n=len(q);z=dict(np.load(W/'original_hft'/f'forecast_fixture_{month}.npz'));e=dict(np.load(D/f'forecast_{month}.npz'));f=z['f'];side=z['s'];entry=np.load(D/f'trail_entry_{month}.npy');capital=500;lev=500;handles=[]
 try:
  h,k=config(old,month,capital,lev,q,f,z,e,entry,1,None);handles.append((old,h));obs=run(old,h,k,n);shadow=np.ascontiguousarray(obs[-1][np.argsort(obs[-1]['i'].astype('i8')*36+obs[-1]['group'],kind='stable')]);assert len(shadow)>0;assert len(np.unique(shadow['i'].astype('i8')*36+shadow['group']))==len(shadow)
  print('observer',month,len(shadow),obs[2][1],flush=True)
  h,k=config(old,month,capital,lev,q,f,z,e,entry,4,shadow);handles.append((old,h));baseline=run(old,h,k,n);print('predecessor',month,baseline[2][1],baseline[3],flush=True)
  h,k=config(new,month,capital,lev,q,f,z,e,entry,4,shadow);handles.append((new,h));assert B(new,'hg_trail_received_enable',[P])(h);candidate=run(new,h,k,n);exact_run(baseline,candidate);print('parity',month,candidate[2][1],candidate[3],flush=True)
  r=validate(h,new,candidate,shadow,q,f,side,month,capital);r.update(month=month,capital=capital,leverage=lev,quotes=n,candidate_pairs=len(f)//2,shadow_episodes=len(shadow),predecessor_exact=True,cash_reconciled=True);results.append(r);print(json.dumps(r),flush=True)
 finally:
  for lib,h in handles:B(lib,'hg_event_free',[P],None)(h)
(W/f'trail_receipt_{"_".join(sys.argv[1:] or ["2","3"])}.json').write_text(json.dumps(dict(status='PASS',scenarios=results),indent=2)+'\n')

"""Active-R99 paired daily native research, only entry heads/schedule differ. Parent lifecycles intact.
Quote history and inherited precomputed forecast functions preserved; no MT5 conversion.
"""
import os,sys,ctypes as C,json,hashlib,zipfile,io,time,importlib.util
from pathlib import Path
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',HYBRIDGATE_COMPACT='1')
P=Path(__file__).resolve().parent;R=P.parent;D=Path('/tmp/hg25/c03/engine');N=D/'native';sys.path.insert(0,str(N));sys.path.insert(0,str(D/'transport'))
import run_clean as r,study as T,transport as V,numpy as np,pandas as pd
from native_trail_bridge import DT,bind,digest
fc=importlib.util.spec_from_file_location('r03_fast_cache',D/'r03/fast_cache.py');fm=importlib.util.module_from_spec(fc);fc.loader.exec_module(fm)
L=C.CDLL(str(P/"engine.so"));L.hg_event_begin.argtypes=r.lib.stream.argtypes;L.hg_event_begin.restype=C.c_void_p;L.configure_chain.argtypes=r.lib.configure_chain.argtypes;L.configure_capital.argtypes=r.lib.configure_capital.argtypes;L.configure_cliff.argtypes=r.lib.configure_cliff.argtypes;L.configure_release.argtypes=r.lib.configure_release.argtypes;L.configure_leverage.argtypes=r.lib.configure_leverage.argtypes;L.configure_hold.argtypes=r.lib.configure_hold.argtypes;L.holding_stat.argtypes=[C.c_int];L.holding_stat.restype=C.c_int64;bind(L);I=C.c_int;p=r.ptr
for fn,args in [('hg_geometry_config',[I]),('hg_branch_configure',[I]*4),('hg_trail_load_prior',[C.c_char_p]),('oc_config',[I,I,C.c_double])]:getattr(L,fn).argtypes=args;getattr(L,fn).restype=I
L.configure_governor.argtypes=[I,r.P,I];L.configure_governor.restype=None;L.governor_stat.argtypes=[I];L.governor_stat.restype=C.c_int64;L.configure_watchdog.argtypes=[I];L.watchdog_stat.restype=C.c_int64
L.configure_coop_trace.argtypes=[C.c_char_p];L.configure_coop_trace.restype=I
assert digest(N/'trajectory_prior.bin')==json.loads((N/'prior_receipt.json').read_text())['model_sha256'];assert L.hg_trail_load_prior(os.fsencode(N/'trajectory_prior.bin'))==1
w=np.ascontiguousarray(np.loadtxt(N/'session_windows_2026.csv',delimiter=',',skiprows=1,dtype='i8'));m=4;q=np.memmap(r.RAW/'month04.bin',r.Q,'r');pin=json.loads(zipfile.ZipFile(next(R.glob('*Corrected_CHECKPOINT*.zip'))).read('clean_v4/quote_pins.json'))[3];assert len(q)==pin['quotes'] and digest(r.RAW/'month04.bin')==pin['sha256']
date=sys.argv[1];route='predicted';cap=int(sys.argv[2]);lat=int(sys.argv[3]);policy=int(sys.argv[4]) if len(sys.argv)>4 else 0;max_groups=int(sys.argv[5]) if len(sys.argv)>5 else 18
H=np.load('/tmp/hg31/restore/entry_handoff_04.npz');F0=H['f'];p0=H['p'][:,1];old=H['decision'];oldscore=H['scores'];th=np.ascontiguousarray(H['th'],'f8');F=np.ascontiguousarray(F0[old>=0],'i4');
# Independently regenerate original decision from exact original score handoff.
router=r.assemble.__globals__['router'];dt=np.ascontiguousarray(q['t'][F0-1],'i8');tt=np.ascontiguousarray(q['t'][F0],'i8');mask=np.ascontiguousarray(H['mask'],'i4');reg=np.empty(len(F0),'i1');assert router.unified_route(len(F0),*[p(x) for x in (dt,tt,p0,mask,oldscore,th)],1,p(reg))==int((old>=0).sum());np.testing.assert_array_equal(reg,old)
start=int(np.datetime64(date,'ms').astype('i8'));stop=start+86400000;keys=q['t'][F0];lo,hi=np.searchsorted(keys,[start,stop]);end=int(np.searchsorted(q['t'],stop,'left'));fa=F0[lo:hi].copy();oa=old[lo:hi].copy();sc=np.ascontiguousarray(oldscore[lo:hi],'f4');parent=p0[lo:hi].copy();n0=len(fa);assert n0>0 and end<len(q)
# Two side-consistent feature rows for every opportunity. Only one may be issued.
f=np.ascontiguousarray(np.repeat(fa,2),'i4');s=np.tile(np.array([0,1],'i1'),n0);n=len(f);orig=np.repeat(oa,2);entry=np.ascontiguousarray(np.repeat(np.column_stack([sc.reshape(-1,14),parent,oa]),2,axis=0),'f4');oracle=np.full(n0,-1,'i1');
if route=='conditional':
 z=np.empty((n0,5),'i4');r.assemble.__globals__['paired'].scan(p(q),len(q),p(fa),n0,p(z));oracle=np.where((z[:,0]>0)&(z[:,1]!=z[:,2]),z[:,2]>z[:,1],-1).astype('i1')
Z=zipfile.ZipFile(next(R.glob('*Daily_Reset*.zip')));prefix=f'evidence/m04_100_500_0/{date}';plan=next(z for z in json.loads(Z.read('evidence/m04_100_500_0/plan.json')) if z['date']==date);assert end==plan['end'];assert fa[0]<=F[plan['lo']]
# Forecast computation: reuse original native features with bounded day chunks, month-global prior-offer cadence.
a=r.Protection(q,f,s,m);pre=(r.A.prefix(q),dict(np.load(r.A.D/'model_4.npz')),dict(np.load(r.A.D/'persist_model_4.npz')),dict(np.load(r.M.D/'model_4.npz')));t0=time.perf_counter();z=fm.cache_hft(q,f,s,m,True,pre);del pre
pe=r.protective_scores(a,q,f,s,F);assert len(pe)==a.off[-1];args=[z[k] for k in ['off7','j7','ch7','off9','j9','score9','pred9','mask9']];xp=np.zeros((1,5),'f4');a.pflat={k:r.Heads(v[0]) for k,v in a.cap.models.items()};a.dflat={k:r.Heads(v[0]) for k,v in a.cap.direct.models.items()};a.groups={k:len(np.unique(v[1]['g'])) for k,v in a.cap.direct.models.items()};r.env['IDX']=a.IDX
cols=np.array(V.VIEWS['transport']);cut=int(pd.Timestamp('2026-04-01',tz='UTC').timestamp()*1000);support=pd.concat([T.load(T.A/f'enriched_{k:02}.csv') for k in range(2,4)]+[T.load(T.A/'stress_enriched.csv')],ignore_index=True);support=support[support.maturity<cut];assert len(support) and support.maturity.max()<cut;models={}
for act in (1,2):
 for sd in (0,1):
  tr=support[(support.act==act)&(support.x0==sd)]
  if len(tr)>=16:models[act,sd]=V.Transport(tr,'transport')
print('FORECASTS',date,route,n,'seconds',round(time.perf_counter()-t0,2),flush=True)
verify=C.CDLL(str(P/'verify_carry.so'));verify.verify.argtypes=[r.P,I,I,r.P,r.P,I,r.P,r.P,I,C.c_double,r.P,r.P];verify.verify.restype=I

for nm,types,ret in [('hg_rt_config',[r.P,I,r.P,I],I),('hg_event_clone',[r.P],r.P),('hg_event_finish',[r.P],I),('hg_event_read',[r.P,r.P,r.P,r.P],I),('hg_event_free',[r.P],None),('hg_event_online',[r.P],I),('hg_event_pair_advance',[r.P,r.P,I,I],I),('hg_event_equity',[r.P],C.c_int64),('hg_event_episode_count',[r.P],I),('hg_event_episodes',[r.P,r.P,I],I),('hg_event_stat',[r.P,I,I],C.c_int64),('cap31_init',[r.P,I,I,r.P,r.P,r.P,r.P],I),('cap31_arm',[r.P,I,I],I),('cap31_probe',[r.P,I,r.P],I),('cap31_trace_read',[r.P,r.P,I],I)]:
 fn=getattr(L,nm);fn.argtypes=types;fn.restype=ret
initial=np.array([cap*100,cap*100,cap*100,0,0,cap*100,1e20,1e20,0,0,0],'f8');zero=np.zeros((n,17),'i8');zero[:,1:5]=-1;zd=np.zeros(36,'i8');placeholder=np.zeros(1,DT);errors=[];counts=[0,0,0];a.n_release=a.n_veto=0
# Identical original PLERCI release callback. Its counters are not read by the decision.
def callback(x,nn,stage):
 try:
  assert nn in (45,60);v=r.original_callback(a,x,nn,stage)
  if v:return v
  if not models:return 0
  assert nn==60;xx=np.ctypeslib.as_array(x,shape=(nn,));act=2 if xx[41] else 1;b=models.get((act,int(xx[0])));counts[0]+=1
  if b is None:return 0
  k=min(256,b.n);ds,ii=b.tree.query((xx[cols]-b.c)/b.s,k=k,workers=1);ds=np.ascontiguousarray(ds/np.sqrt(len(cols)),'f8');ii=np.ascontiguousarray(ii,'i4');v=np.empty(23,'f8');V.lib.transport(p(ii),p(ds),k,p(b.g),p(b.d),p(b.Y),32,float(xx[7]),p(v))
  if T.gate(v[None])[0]:counts[act]+=1;return act
  return 0
 except Exception as e:errors.append(repr(e));return 0
cb=r.RELEASE(callback)
def make(mode):
 L.configure_governor(2,p(w),len(w));L.configure_chain(p(a.chain));L.configure_capital(p(a.ep),p(xp),1);L.configure_cliff(p(a.cliff['nodes']),p(a.cliff['roots']),p(a.cliff['ends']),6,0);L.configure_release(-1,-1,-1,0,2,C.cast(cb,r.P));L.configure_leverage(500.);L.configure_hold(*[p(z[k]) for k in ['h7off','h7act','h7trend','h7pred']],3);assert L.hg_geometry_config(0)==1;assert L.hg_branch_configure(0,-1,-1,1)==1;assert L.oc_config(0,0,0.)==1;L.configure_watchdog(1);assert L.configure_coop_trace(None)==1;L.hg_trail_set_variant(7,a.weight)
 assert L.hg_trail_configure(mode,p(entry),n,p(placeholder) if mode==4 else None,1 if mode==4 else 0,None)==1;assert L.hg_rt_config(None,0,None,0)==1
 h=L.hg_event_begin(p(q),end,end,p(f),p(s),n,*[p(v) for v in args],2,lat,1,p(initial),p(zero),p(zd),p(a.off),p(a.j),p(a.typ),p(pe),0.,a.weight,a.buffer,13,1,int(f[0]));assert h
 assert L.cap31_init(h,policy,0,p(sc),p(oa),p(oracle),p(th))==1;assert L.dl41_enable(h)==1;assert L.dl41_mode(h,0)==1;assert L.hg42_enable(h)==1;assert L.sp43_init(h,experiment,p(advice),p(original_state),p(group),p(legacy))==1;return h
def pair():
 g=make(1),make(4);assert L.hg_event_online(g[1])==1;return g
def advance(g,j):assert L.hg_event_pair_advance(*g,int(j),1)==1
def read(h):
 st=np.empty_like(initial);o=np.empty_like(zero);d=np.empty_like(zd);assert L.hg_event_read(h,p(st),p(o),p(d))==1;return st,o,d
def trace(h):
 t=np.empty((n0,12),'i8');assert L.cap31_trace_read(h,p(t),n0)==1;return t
def stats(h):return np.array([L.hg_event_stat(h,t,k) for t,m in [(0,24),(1,8),(2,2),(3,1),(4,5),(5,8)] for k in range(m)],'i8')
def eps(h):
 v=np.empty(L.hg_event_episode_count(h),DT);assert L.hg_event_episodes(h,p(v),len(v))==1;return v
def clone(g):
 zz=tuple(L.hg_event_clone(h) for h in g);assert all(zz)
 for h,k in zip(g,zz):
  for x,y in zip(read(h),read(k)):np.testing.assert_array_equal(x,y)
  np.testing.assert_array_equal(stats(h),stats(k));np.testing.assert_array_equal(eps(h),eps(k));np.testing.assert_array_equal(trace(h),trace(k))
 return zz
def free(g):
 for h in g:L.hg_event_free(h)
def verify_partial(h,j):
 st,o,d=read(h);sett=o[:,14]>0;ii=np.flatnonzero(sett);jj=o[ii,1];assert np.all(jj<j) and np.all(jj>f[ii]);v=np.where(s[ii],q['b'][f[ii]]-q['a'][jj]-2,q['b'][jj]-q['a'][f[ii]]-2)*o[ii,16];np.testing.assert_array_equal(v,o[ii,5]);assert int(v.sum())==round(st[0]-initial[0]);op=(o[:,0]==1)&~sett;ii=np.flatnonzero(op);v=np.where(s[ii],q['b'][f[ii]]-q['a'][j-1]-2,q['b'][j-1]-q['a'][f[ii]]-2)*o[ii,16];assert int(round(st[0])+v.sum())==L.hg_event_equity(h);return st,o,d

for nm,types,ret in [('dl41_enable',[r.P],I),('dl41_mode',[r.P,I],I),('dl41_authority',[r.P,r.P,I],I),('dl41_count',[r.P],I),('dl41_read',[r.P,r.P,I],I),('dl41_views',[r.P,r.P,I],I),('dl41_stat',[r.P,I],C.c_int64)]:
 fn=getattr(L,nm);fn.argtypes=types;fn.restype=ret
assert os.getenv('DL41_MODE','0')=='0', 'rejected rule disabled'
assert policy in (0,1,2)
L.hg42_enable.argtypes=[r.P];L.hg42_enable.restype=I;L.hg42_read.argtypes=[r.P,r.P,r.P,I];L.hg42_read.restype=I
L.sp43_init.argtypes=[r.P,I,r.P,r.P,r.P,r.P];L.sp43_init.restype=I;L.sp43_read.argtypes=[r.P,r.P,r.P,I];L.sp43_read.restype=I
advice=np.ascontiguousarray(np.load('/tmp/hg43/advice_v12.npy',mmap_mode='r')[lo:hi],'f4');vv=np.load('/tmp/hg43/v12_advice.npz');group=np.ascontiguousarray(vv['groups'][lo:hi],'i1');legacy=np.ascontiguousarray(np.load('/tmp/hg43/v12_legacy.npy')[lo:hi],'i1');original_state=np.ascontiguousarray(H['state'][lo:hi],'i1')
for experiment in map(int,os.getenv('EXPERIMENTS','0,12,13,14').split(',')):
 out=P/'native_v12'/date/str(cap)/str(lat)/str(policy)/str(experiment);out.mkdir(parents=True,exist_ok=True)
 main=pair();start0=time.perf_counter();advance(main,end);assert all(L.hg_event_finish(h)==1 for h in main)
 for name,h in zip(('observer','active'),main):
  st,o,d=verify_partial(h,end);tr=trace(h);ref=R/'hg_restart42'/'native'/date/str(cap)/str(lat)/str(policy)/(name+'.npz');oldref=R/'hg_entry_capacity31'/'native'/date/str(policy)/route/f'{cap}_{lat}_{name}.npz'
  if experiment==0:
   rr=np.load(R/'hg_loss_focus46'/'native_v12'/date/str(cap)/str(lat)/str(policy)/'0'/(name+'.npz'))
   for val,key in [(st,'state'),(o,'o'),(tr,'trace')]:np.testing.assert_array_equal(val,rr[key],err_msg=name+' '+key)
   if 'diag' in rr:np.testing.assert_array_equal(d,rr['diag'])
  rows=np.empty((L.dl41_count(h),23),'i8');assert L.dl41_read(h,p(rows),len(rows))==1
  t=np.empty((n0,12),'f8');top=np.empty((n0,84),'f4');assert L.sp43_read(h,p(t),p(top),n0)==1
  assert (t[:,1]>=0).sum()==(t[:,2]>=0).sum();np.testing.assert_array_equal(t[:,0],fa-1);assert experiment==5 or np.all(t[t[:,1]!=t[:,2],3:5]>0)
  np.testing.assert_array_equal(top,np.memmap('/tmp/hg43/topology_reference.bin','f4','r',shape=(len(F0),84))[lo:hi]);np.testing.assert_array_equal(rows[:,0],f[o[:,0]==1]);assert len(rows)==(o[:,0]==1).sum()
  L.sp46_read_early.argtypes=[r.P,r.P,I];L.sp46_read_early.restype=I;early=np.empty((len(rows),8),'i8');assert L.sp46_read_early(h,p(early),len(rows))==1
  L.sp49_read_persistence.argtypes=[r.P,r.P,I];L.sp49_read_persistence.restype=I;persist=np.empty((len(rows),2,2,8),'i4');assert L.sp49_read_persistence(h,p(persist),len(rows))==1
  L.sp49_read_executable.argtypes=[r.P,r.P,I];L.sp49_read_executable.restype=I;exe=np.empty((len(rows),2,2,10),'i8');assert L.sp49_read_executable(h,p(exe),len(rows))==1
  np.savez_compressed(out/(name+'.tmp.npz'),persist=persist,executable=exe,early=early,ledger=rows,decision=fa-1,specialist=t,state=st,o=o,f=f,s=s,trace=tr,diag=d)
  os.replace(out/(name+'.tmp.npz'),out/(name+'.npz'))
  settled=o[:,14]>0;net=int(o[settled,5].sum());wins=int((o[settled,5]>0).sum());loss=int((o[settled,5]<0).sum());info=dict(date=date,cap=cap,lat=lat,policy=policy,experiment=experiment,lane=name,rows=len(rows),closed=int(settled.sum()),wins=wins,losses=loss,net_cents=net,min_equity=float(st[2]),drawdown=float(st[4]),changes=int((t[:,1]!=t[:,2]).sum()),actual_covered=int((t[:,3]>0).sum()),virtual_covered=int((t[:,4]>0).sum()),topology_values=int(top.size),reference=experiment==0,receipt_sha=digest(out/(name+'.npz')))
  (out/(name+'.json')).write_text(json.dumps(info,indent=2));print(info,flush=True)
 free(main);assert not a.errors and not errors,(a.errors,errors)
 print('finished',experiment,time.perf_counter()-start0,flush=True)

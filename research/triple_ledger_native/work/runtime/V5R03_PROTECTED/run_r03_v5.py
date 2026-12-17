
"""Complete Clean WHATIF V4 methodology, three authorized protection updates only.
Full month by default. No predicted-side or fallback restriction. R03 dynamic lot and session governor.
"""
import os,sys,json,hashlib,ctypes as C,zipfile,io,time
from pathlib import Path
D=Path(__file__).resolve().parent; N=D/'native'; sys.path.insert(0,str(N));sys.path.insert(0,str(D/'transport'));os.environ['HYBRIDGATE_COMPACT']='1'
import run_clean as r
import study as T,transport as V
from native_trail_bridge import DT,bind,digest
import numpy as np,pandas as pd
from spool import Spool
# R03 fast_cache is original pinned implementation with documented array parity.
import importlib.util
fc=importlib.util.spec_from_file_location("r03_fast_cache",D/"r03/fast_cache.py"); fm=importlib.util.module_from_spec(fc);fc.loader.exec_module(fm);r.cache_hft=fm.cache_hft
m,cap,lat,lev=map(int,sys.argv[1:5]); tag=f'm{m:02}_{cap}_{lev}_{lat}';out=D/'r03_evidence'/tag;out.mkdir(parents=True,exist_ok=True)
if (out/'complete.json').exists():print('ALREADY',tag);sys.exit(0)
lib=r.lib;I=C.c_int;p=r.ptr;bind(lib)
for fn,args in [('hg_geometry_config',[I]),('hg_branch_configure',[I]*4),('hg_trail_load_prior',[C.c_char_p]),('oc_config',[I,I,C.c_double])]:getattr(lib,fn).argtypes=args;getattr(lib,fn).restype=I
parent=C.CDLL(str(D/'r03/stream_release.so'))
lib.configure_governor.argtypes=[I,r.P,I];lib.configure_governor.restype=None;lib.governor_stat.argtypes=[I];lib.governor_stat.restype=C.c_int64
w=np.ascontiguousarray(np.loadtxt(N/'session_windows_2026.csv',delimiter=',',skiprows=1,dtype='i8'))
for fn in ['stream','configure_leverage','configure_chain','configure_capital','configure_cliff','configure_release','configure_hold','holding_stat','configure_governor','governor_stat']:
 getattr(parent,fn).argtypes=getattr(lib,fn).argtypes;getattr(parent,fn).restype=getattr(lib,fn).restype
pin=json.loads((D/'clean_v4/quote_pins.json').read_text())[m-1]
q0=np.memmap(r.RAW/f'month{m:02}.bin',r.Q,'r');assert len(q0)==pin['quotes'] and digest(r.RAW/f'month{m:02}.bin')==pin['sha256']
f,s,orig,meta=r.assemble(m,q0,conditional_direction=True)
with zipfile.ZipFile(D.parent/'HybridGate_Operational_Governor_R03_Full_Comparison_20261130.zip') as zz:
 ar=np.load(io.BytesIO(zz.read(f'receipts/month{m:02}.npz')));assert all(np.array_equal(a,ar[k]) for a,k in ((f,'f'),(s,'s'),(orig,'original')))
 md=json.loads(ar['metadata'].item());key=next(k for k,v in md.items() if v['record']['initial_capital']==cap and v['record']['latency_ms']==lat and v['record']['leverage']==lev and v['record']['scenario']=='ladder')
 al=md[key]['receipt_alias'];arch=ar['base'].copy()
 if al!='base':arch[ar['idx_'+al]]+=ar['delta_'+al]
 assert hashlib.sha256(arch.tobytes()).hexdigest()==md[key]['receipt_sha256']
 arch_st=ar['state_'+key].copy();arch_diag=ar['diag_'+key].copy();arch_feedback=md[key]['record']['holding_feedback']
# Extract a read-only context view from the very same upstream offer bundle. Original
# entry assembly and router are byte-identical; no authority to change anchors or sides.
offers=np.fromfile(r.OFF/f'offers{m}.bin',r.OFFER);offers=offers[offers['fill']<len(q0)]
ix=np.searchsorted(offers['fill'],f);assert np.array_equal(offers['fill'][ix],f)
entry=np.ascontiguousarray(np.column_stack([offers['scores'][ix].reshape(-1,14),offers['parent'][ix],orig]),'f4')
n=len(f);q=q0
if m<9 and q0['t'][-1]-q0['t'][f[-1]]<31000:
 boundary=r.RAW/f'month{m+1:02}.bin'
 if not boundary.exists():
  boundary=r.RAW/f'month{m+1:02}_first.bin'
  pins=json.loads((D/'boundary_pins.json').read_text());assert digest(boundary)==pins[str(m+1)]
 else:assert digest(boundary)==json.loads((D/'clean_v4/quote_pins.json').read_text())[m]['sha256']
 q=np.concatenate([q0,np.memmap(boundary,r.Q,'r')[:1]])
a=r.Protection(q,f,s,m)
# Reuse the previously calculated exact inference bytes only if source logic,
# quote SHA, full anchor/side identity and every forecast digest match.
prev=D.parent/'HybridGate_WHATIF_V5_20261201'
spdir=prev/'scratch'/f'{m}_0_{n}_whatif'; from_old=False
if m>=2:
 if (spdir/'progress.json').exists():
  ident=json.loads((spdir/'progress.json').read_text())['identity'];assert ident==dict(month=m,lo=0,hi=n,conditional=True,quote_sha=pin['sha256'],side=hashlib.sha256(s.tobytes()).hexdigest(),source=digest(prev/'native/inference_helpers.py'))
  assert (prev/'native/inference_helpers.py').read_text().replace("W=pathlib.Path('/tmp/hg_integrated/models'); R=pathlib.Path('/tmp/hg_integrated/root')","W=D.parent/'models'; R=D.parent/'root'")== (N/'inference_helpers.py').read_text()
  sp=Spool.__new__(Spool);sp.d=spdir;sp.s=json.loads((spdir/'progress.json').read_text());assert sp.progress('hft')==n and sp.progress('protection')==n;assert all((spdir/(k+'.dat')).stat().st_size==int(np.prod(v['shape']))*np.dtype(v['dtype']).itemsize for k,v in sp.s['arrays'].items());from_old=True
 else:
  sp=Spool(D/'scratch'/f'm{m:02}',dict(month=m,n=n,decision_digest=meta['decision_digest'],side=hashlib.sha256(s.tobytes()).hexdigest(),source=digest(N/'inference_helpers.py')))
  if sp.progress('hft')<n:
   prepared=(r.A.prefix(q),dict(np.load(r.A.D/f'model_{m}.npz')),dict(np.load(r.A.D/f'persist_model_{m}.npz')),dict(np.load(r.M.D/f'model_{m}.npz')))
   for lo in range(sp.progress('hft'),n,1800):
    hi=min(n,lo+1800);part=r.cache_hft(q,f[lo:hi],s[lo:hi],m,True,prepared);sp.append('hft',hi,part);del part;print('HFT',m,hi,n,flush=True)
   del prepared
  for lo in range(sp.progress('protection'),n,2000):
   hi=min(n,lo+2000);v=r.protective_scores(a,q,f[lo:hi],s[lo:hi],f);sp.append('protection',hi,dict(forecastE=v,jE=a.j,kindE=a.typ,offE=a.off));print('PLERCI',m,hi,n,flush=True)
 z={k:sp.get(k) for k in ['off7','j7','ch7','off9','j9','score9','pred9','mask9','h7off','h7act','h7trend','h7pred']}
 pe=sp.get('forecastE');a.j=sp.get('jE');a.typ=sp.get('kindE');a.off=sp.get('offE')
else:z=r.cache_hft(q,f,s,m,False);pe=np.empty((0,65),'f4')
xp=np.zeros((1,5),'f4')
if m>=4:
 a.pflat={k:r.Heads(v[0]) for k,v in a.cap.models.items()};a.dflat={k:r.Heads(v[0]) for k,v in a.cap.direct.models.items()};a.groups={k:len(np.unique(v[1]['g'])) for k,v in a.cap.direct.models.items()};r.env['IDX']=a.IDX
models={};cols=np.array(V.VIEWS['transport']);support_rows=0
if m>=3:
 cut=int(pd.Timestamp(f'2026-{m:02}-01',tz='UTC').timestamp()*1000);support=pd.concat([T.load(T.A/f'enriched_{k:02}.csv') for k in range(2,min(m,6))]+[T.load(T.A/'stress_enriched.csv')],ignore_index=True);support=support[support.maturity<cut];assert len(support) and support.maturity.max()<cut;support_rows=len(support)
 for act in (1,2):
  for sd in (0,1):
   tr=support[(support.act==act)&(support.x0==sd)]
   if len(tr)>=16:models[act,sd]=V.Transport(tr,'transport')
 assert digest(N/'trajectory_prior.bin')==json.loads((N/'prior_receipt.json').read_text())['model_sha256'];assert lib.hg_trail_load_prior(os.fsencode(N/'trajectory_prior.bin'))==1
args=[z[k] for k in ['off7','j7','ch7','off9','j9','score9','pred9','mask9']]
identity=dict(month=m,anchors=n,capital=cap,latency=lat,leverage=lev,conditional=True,entry=meta,quote_sha=pin['sha256'],support_rows=support_rows,source_hashes={x.name:digest(x) for x in sorted(N.iterdir()) if x.is_file() and x.suffix in ('.cpp','.hpp','.py','.bin','.csv','.json')},forecasts={k:hashlib.sha256(np.ascontiguousarray(v).tobytes()).hexdigest() for k,v in z.items()},pe_sha=hashlib.sha256(pe.tobytes()).hexdigest(),governor="R03_ladder_nyplus7")
if from_old:
 old=json.loads((prev/'evidence'/f'm{m:02}_2026-{m:02}-01T00-00_100_0_100000_whatif'/'complete.json').read_text())['identity']
 assert identity['forecasts']==old['forecast_hashes'] and identity['pe_sha']==old['pe_sha']
print('PREPARED',tag,n,flush=True)
verify=C.CDLL(str(D/'verify.so'));verify.verify.argtypes=[r.P,I,I,r.P,r.P,I,r.P,C.c_int64,I,C.c_double,r.P,r.P];verify.verify.restype=I
def atomic(path,obj):
 t=path.with_suffix('.tmp');t.write_text(json.dumps(obj,indent=2));os.replace(t,path)
def run(name,library,mode,watch,transport_on,shadow=None):
 jf=out/(name+'.json');nf=out/(name+'.npz');ef=out/(name+'_episodes.bin');counts=[0,0,0];errors=[]
 if jf.exists() and nf.exists() and (mode==0 or ef.exists()):
  saved=json.loads(jf.read_text());assert saved['identity']==identity and saved['receipt_sha']==digest(nf)
  if mode:assert saved['episode_sha']==digest(ef)
  return saved
 a.errors=[];a.n_release=a.n_veto=0
 def cbfn(x,nn,stage):
  try:
   assert nn in (45,60)
   if m>=4:
    v=r.original_callback(a,x,nn,stage)
    if v:return v
   if not transport_on or not models:return 0
   assert nn==60
   x=np.ctypeslib.as_array(x,shape=(nn,));act=2 if x[41] else 1; b=models.get((act,int(x[0])));counts[0]+=1
   if b is None:return 0
   k=min(256,b.n);ds,ix=b.tree.query((x[cols]-b.c)/b.s,k=k,workers=1);ds=np.ascontiguousarray(ds/np.sqrt(len(cols)),'f8');ix=np.ascontiguousarray(ix,'i4');v=np.empty(23,'f8');V.lib.transport(ix.ctypes.data,ds.ctypes.data,k,b.g.ctypes.data,b.d.ctypes.data,b.Y.ctypes.data,32,float(x[7]),v.ctypes.data)
   if T.gate(v[None])[0]:counts[act]+=1;return act
   return 0
  except Exception as e:errors.append(repr(e));return 0
 cb=r.RELEASE(cbfn) if m>=4 or transport_on and models else None
 L=library;L.configure_governor(2,p(w),len(w));L.configure_chain(p(a.chain));L.configure_capital(p(a.ep),p(xp),int(m>=2));L.configure_cliff(*((p(a.cliff['nodes']),p(a.cliff['roots']),p(a.cliff['ends']),6,0) if a.cliff else (None,None,None,0,0)));L.configure_release(-1,-1,-1,0,2,C.cast(cb,r.P) if cb else None);L.configure_leverage(float(lev));L.configure_hold(*([p(z[k]) for k in ['h7off','h7act','h7trend','h7pred']] if m>=2 else [None]*4),3 if m>=2 else 0)
 ext=L is lib
 if ext:
  assert L.hg_geometry_config(0)==1;assert L.hg_branch_configure(0,-1,-1,1)==1
  assert L.oc_config(0,0,0.)==1;L.configure_watchdog(watch);L.configure_coop_trace(None);L.hg_trail_set_variant(7 if m>=3 else 4,a.weight)
  tmp=ef.with_suffix('.tmp');assert L.hg_trail_configure(mode,p(entry),n,None if shadow is None else p(shadow),0 if shadow is None else len(shadow),os.fsencode(tmp) if mode else None)==1
 st=np.array([cap*100,cap*100,cap*100,0,0,cap*100,1e20,1e20,0,0,0],'f8');o=np.zeros((n,17),'i8');o[:,1:5]=-1;diag=np.zeros(36,'i8')
 L.stream(p(q),len(q),len(q0),p(f),p(s),n,*[p(v) for v in args],2,lat,1,p(st),p(o),p(diag),p(a.off),p(a.j),p(a.typ),p(pe),0.,a.weight,a.buffer,13 if m>=2 else 0,1,int(f[0]))
 if ext:L.hg_trail_finish();L.finish_coop_trace()
 assert not a.errors and not errors,(a.errors,errors)
 u=o[:,14]>0;jj=o[u,1];ff=f[u];ss=s[u];v=o[u,5]
 assert np.array_equal(v,o[u,16]*np.where(ss,q['b'][ff]-q['a'][jj]-2,q['b'][jj]-q['a'][ff]-2))
 assert v.sum()==round(st[0]-cap*100) and not diag[18] and np.array_equal(o[u,7],q['t'][jj]-q['t'][ff]>=30000) and np.array_equal(q['t'][jj],o[u,4])
 # exact earliest eligible quote; timestamp and ordinal must both be respected
 delays=np.full(len(jj),lat,dtype='i8')
 if lat==-2:
  x=q['t'][ff].astype('u8')+ff.astype('u8')*np.uint64(0x9e3779b97f4a7c15)+ss.astype('u8')
  x=(x^(x>>np.uint64(30)))*np.uint64(0xbf58476d1ce4e5b9);x=(x^(x>>np.uint64(27)))*np.uint64(0x94d049bb133111eb);x^=x>>np.uint64(31)
  delays=np.array([0,250,1000,2000],dtype='i8')[(x&np.uint64(3)).astype('i8')]
 req=o[u,2];tm=o[u,3];expected=np.maximum(req+1,np.searchsorted(q['t'],tm+delays,side='left'))
 expected=np.where(req<0,np.maximum(expected,np.searchsorted(q['t'],tm,side='right')),expected)
 assert np.array_equal(jj,expected),(np.count_nonzero(jj!=expected),name)
 o17=np.ascontiguousarray(o)
 vs=np.zeros(9,'f8');stats=np.zeros(3,'i8');assert verify.verify(p(q),len(q),int(f[0]),p(f),p(s),n,p(o17),cap*100,1,float(lev),p(vs),p(stats))==0;np.testing.assert_allclose(vs,st[[0,1,2,3,4,8,9,6,7]],rtol=1e-10,atol=1e-7)
 feedback=[int(L.holding_stat(k)) for k in range(8)]
 tt=q['t'][ff]; wi=np.searchsorted(w[:,0],tt,side='right')-1;assert (wi>=0).all() and (tt<w[wi,1]).all()
 if name in ('R03','Disabled_extension'):
  assert int(L.governor_stat(0))==md[key]['record']['session_denied'] and int(L.governor_stat(1))==md[key]['record']['session_requests'];assert np.array_equal(o,arch) and np.array_equal(st,arch_st) and np.array_equal(diag,arch_diag) and feedback==arch_feedback,('parent parity failed',name,np.count_nonzero(o!=arch),np.max(abs(st-arch_st)),np.count_nonzero(diag!=arch_diag),feedback,arch_feedback)
 if mode:
  ep=np.fromfile(tmp,DT);assert np.all(ep['end']>ep['anchor']) and np.array_equal(ep['f'],f[ep['i']]) and np.array_equal(ep['s'],s[ep['i']]);eo=o[ep['i']];assert np.array_equal(eo[:,1],ep['end']) and np.array_equal(eo[:,5],ep['net'].astype('i8')*ep['units']);tmp.replace(ef)
 np.savez_compressed(out/(name+'.tmp.npz'),f=f,s=s,original=orig,o=o,state=st,diag=diag);(out/(name+'.tmp.npz')).replace(nf)
 res=dict(identity=identity,name=name,net=int(v.sum()),gross_loss=int(-v[v<0].sum()),gross_profit=int(v[v>0].sum()),ending=int(st[0]),min_equity=float(st[2]),dd=float(st[4]),closed=int(u.sum()),wins=int((v>0).sum()),buy=int(v[ss==0].sum()),sell=int(v[ss==1].sum()),margin_denied=int(diag[14]),capacity_denied=int(diag[13]),deadline=int(diag[2]),stopouts=int(diag[11]),hft07_commits=int(o[:,8].sum()),hft09_selected=int((o[:,9]>0).sum()),holding_feedback=feedback,early_exits=int(diag[19]),transport_queries=counts[0],transport_release=counts[1],transport_veto=counts[2],watchdog_requests=int(L.watchdog_stat()) if ext else 0,triggers=int(L.hg_trail_stat(5)) if ext else 0,commits=int(L.hg_trail_stat(7)) if ext else 0,mature_actual=int(L.hg_trail_stat(0)) if ext else 0,mature_corrective=int(L.hg_trail_stat(1)) if ext else 0,episode_sha=digest(ef) if mode else None,receipt_sha=digest(nf),session_denied=int(L.governor_stat(0)),session_requests=int(L.governor_stat(1)),volume_units=int(o[u,16].sum()),unit_net=int((v//o[u,16]).sum()),verified=True)
 atomic(jf,res);print(name,res['net'],res['gross_loss'],counts,res['triggers'],res['deadline'],flush=True);return res
base=run('R03',parent,0,0,0)
disabled=run('Disabled_extension',lib,0,0,0)
shadow=run('V5_release_watchdog',lib,1 if m>=2 else 0,1,1)
if m>=2:
 eps=np.fromfile(out/'V5_release_watchdog_episodes.bin',DT);ids=eps['i'].astype('i8')*36+eps['group'];assert len(np.unique(ids))==len(ids);eps=np.ascontiguousarray(eps[np.argsort(ids,kind='stable')])
 v5=run('Clean_V5',lib,4,1,1,eps)
else:v5=run('Clean_V5',lib,0,1,1)
atomic(out/'complete.json',dict(identity=identity,results=[base,disabled,shadow,v5]));print('COMPLETE',tag,flush=True)

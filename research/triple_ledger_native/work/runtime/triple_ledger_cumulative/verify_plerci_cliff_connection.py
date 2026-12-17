"""Source-preserving HFT07/HFT09 integration on recorded later-month quotes.
Frozen archived R99 predicted directions only; no conditional oracle, no refit.
PLERCI/R03/trailing full authority is not enabled in this isolated holding test.
"""
import pathlib,os,sys,ctypes as C,json,numpy as np
W=pathlib.Path(__file__).resolve().parent;D=W/'original_hft';os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
# Exact inherited V1 history and grader callbacks, no new fitting.
s=(W/'run_native.py').read_text();exec(compile(s[:s.index('MODE=sys.argv[1]')],str(W/'run_native.py'),'exec'))
lib=C.CDLL(str(W/'engine_aovl_plerci_cliff_observer.so'))
def B(name,args,ret=I):a=getattr(lib,name);a.argtypes=args;a.restype=ret;return a
F=C.c_double;L=C.c_int64
begin=B('hg_event_begin',[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*4+[F,F,F,I,I,I],P);advance=B('hg_event_advance',[P,I]);finish=B('hg_event_finish',[P]);read=B('hg_event_read',[P,P,P,P]);free=B('hg_event_free',[P],None)
stat=B('hg_event_stat',[P,I,I],L);cnt=B('hg_hft_lifecycle_count',[P]);rec=B('hg_hft_lifecycle_read',[P,I,L,P,P]);peer=B('hg_hft_lifecycle_recipient',[P,I,I,I,I,I,I,L,P,P]);lc=B('hg_aovl_lane_count',[P,I,I,I,I]);lr=B('hg_aovl_lane_read',[P,I,I,I,I,I,L,P,P,P,P]);menu=B('hg_hft_menu_read',[P,I,I,I,L,P,P,P]);menup=B('hg_hft_menu_recipient',[P,I,I,I,I,I,I,I,L,P,P,P]);results=[]
for month in map(int,sys.argv[1:] or [4]):
 full=np.memmap(W.parent/'tl_range05_scratch/raw'/f'month{month:02}.bin',QT,'r');q=full[:35116];n=len(q);z=dict(np.load(D/f'forecast_fixture_{month}.npz'));f=z['f'];side=z['s'];N=len(f);s0=z['chosen'];scores=np.zeros((len(s0),14),'f4');th=np.zeros(2,'f8');off=np.zeros(N+1,'i4');empty=np.zeros(1,'i4');ch=np.zeros(1,'i1');fe=np.zeros(65,'f4');st=np.array([10000,10000,10000,0,0,10000,1e20,1e20,0,0,0],'f8');out=np.zeros((N,17),'i8');out[:,1:5]=-1;diag=np.zeros(36,'i8');h=clone=0
 try:
  B('configure_leverage',[F],None)(50.);B('configure_hold',[P,P,P,P,I],None)(*[ptr(z[k]) for k in ['h7off','h7act','h7trend','h7pred']],3)
  e=dict(np.load(W/f'original_plerci/forecast_{month}.npz'));xp=np.zeros((1,5),'f4');B('configure_chain',[P],None)(ptr(e['chain']));B('configure_capital',[P,P,I],None)(ptr(e['ep']),ptr(xp),1)
  if '--active' in os.environ.get('TL_CLIFF_ARGS',''):
   bank=dict(np.load(W/f'original_plerci/plerci_cliff/model_{month:02}.npz'));B('configure_cliff',[P,P,P,I,I],None)(*[ptr(bank[k]) for k in ('nodes','roots','ends')],6,0)
  h=begin(ptr(q),n,n,ptr(f),ptr(side),N,*[ptr(z[k]) for k in ['off7','j7','ch7','off9','j9','score9','pred9','mask9']],2,0,1,ptr(st),ptr(out),ptr(diag),*[ptr(e[k]) for k in ['off','j','kind','p']],0.,float(e['weight']),float(e['buffer']),13,1,int(f[0]));assert h
  assert B('cap31_init',[P,I,I,P,P,P,P])(h,0,0,ptr(scores),ptr(s0),None,ptr(th));assert B('dl41_enable',[P])(h);assert B('hg42_enable',[P])(h);assert B('hg3_enable',[P])(h);assert B('hg_aovl_bind',[P,H,O,G,R,RL])(h,history,oracle,grade,R(),RL())
  assert B('hg_hft_lifecycle_enable',[P])(h);clone=B('hg_event_clone',[P],P)(h);assert clone;assert B('hg_plerci_enable',[P])(h);assert advance(h,n),errors;assert finish(h) and read(h,ptr(st),ptr(out),ptr(diag));assert not errors,errors
  assert out[:,5].sum()==round(st[0]-10000)
  st0,o0,d0=st.copy(),out.copy(),diag.copy();assert advance(clone,n) and finish(clone) and read(clone,ptr(st),ptr(out),ptr(diag));assert np.array_equal(st0,st) and np.array_equal(o0,out) and np.array_equal(d0,diag)
  from plerci_cliff_connection import CliffReceiver
  receiver=CliffReceiver(lib,h,q,f,side,out,month,latency=0,leverage=50.,schedule_side=s0)
  result=receiver.connect(n-1);result['binding_counts']={kind:sum(len(receiver.fit_arguments(k,int(q['t'][-1]),kind)) for k in receiver.lanes) for kind in ('economic','pool')};result['memory_queries']=[receiver.memory_at(k,n-1,k[1],1,10.,0.,5.) for k in receiver.memory_lanes];result.update(month=month,quotes=n,closed=int(out[:,14].sum()),quote_hash=__import__('hashlib').sha256(memoryview(q)).hexdigest())
  (W/('plerci_cliff_memory_receipt.json' if '--active' in os.environ.get('TL_CLIFF_ARGS','') else 'plerci_cliff_receipt.json')).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
  assert result['cliff_events']>0 and sum(result['deliveries_by_recipient'].values())>0

  print('native journal',int(out[:,14].sum()),'cash',int(out[:,5].sum()),'quotes',len(q),flush=True)
 finally:
  if h:free(h)
  if clone:free(clone)

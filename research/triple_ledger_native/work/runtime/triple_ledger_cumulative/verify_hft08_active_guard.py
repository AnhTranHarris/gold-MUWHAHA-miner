"""Source-preserving HFT07/HFT09 integration on recorded later-month quotes.
Frozen archived R99 predicted directions only; no conditional oracle, no refit.
PLERCI/R03/trailing full authority is not enabled in this isolated holding test.
"""
import pathlib,os,sys,ctypes as C,json,numpy as np
W=pathlib.Path(__file__).resolve().parent;D=W/'original_hft';os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
# Exact inherited V1 history and grader callbacks, no new fitting.
s=(W/'run_native.py').read_text();exec(compile(s[:s.index('MODE=sys.argv[1]')],str(W/'run_native.py'),'exec'))
lib=C.CDLL(str(W/'engine_aovl_hft08_active_guard.so'))
def B(name,args,ret=I):a=getattr(lib,name);a.argtypes=args;a.restype=ret;return a
F=C.c_double;L=C.c_int64
begin=B('hg_event_begin',[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*4+[F,F,F,I,I,I],P);advance=B('hg_event_advance',[P,I]);finish=B('hg_event_finish',[P]);read=B('hg_event_read',[P,P,P,P]);free=B('hg_event_free',[P],None)
stat=B('hg_event_stat',[P,I,I],L);cnt=B('hg_hft_lifecycle_count',[P]);rec=B('hg_hft_lifecycle_read',[P,I,L,P,P]);peer=B('hg_hft_lifecycle_recipient',[P,I,I,I,I,I,I,L,P,P]);lc=B('hg_aovl_lane_count',[P,I,I,I,I]);lr=B('hg_aovl_lane_read',[P,I,I,I,I,I,L,P,P,P,P]);menu=B('hg_hft_menu_read',[P,I,I,I,L,P,P,P]);menup=B('hg_hft_menu_recipient',[P,I,I,I,I,I,I,I,L,P,P,P]);results=[]
for month in map(int,sys.argv[1:] or [2]):
 full=np.memmap(W.parent/'tl_range05_scratch/raw'/f'month{month:02}.bin',QT,'r');q=full[:35116];n=len(q);z=dict(np.load(D/f'forecast_fixture_{month}.npz'));f=z['f'];side=z['s'];N=len(f);s0=z['chosen'];scores=np.zeros((len(s0),14),'f4');th=np.zeros(2,'f8');off=np.zeros(N+1,'i4');empty=np.zeros(1,'i4');ch=np.zeros(1,'i1');fe=np.zeros(65,'f4');st=np.array([50000,50000,50000,0,0,50000,1e20,1e20,0,0,0],'f8');out=np.zeros((N,17),'i8');out[:,1:5]=-1;diag=np.zeros(36,'i8');h=clone=0
 try:
  B('configure_leverage',[F],None)(500.);B('configure_hold',[P,P,P,P,I],None)(*[ptr(z[k]) for k in ['h7off','h7act','h7trend','h7pred']],3)
  h=begin(ptr(q),n,n,ptr(f),ptr(side),N,*[ptr(z[k]) for k in ['off7','j7','ch7','off9','j9','score9','pred9','mask9']],2,0,1,ptr(st),ptr(out),ptr(diag),ptr(off),ptr(empty),ptr(ch),ptr(fe),0.,0.,0.,0,1,int(f[0]));assert h
  assert B('cap31_init',[P,I,I,P,P,P,P])(h,0,0,ptr(scores),ptr(s0),None,ptr(th));assert B('dl41_enable',[P])(h);assert B('hg42_enable',[P])(h);assert B('hg3_enable',[P])(h);assert B('hg_aovl_bind',[P,H,O,G,R,RL])(h,history,oracle,grade,R(),RL());clone=B('hg_event_clone',[P],P)(h);assert clone
  assert B('hg_hft_lifecycle_enable',[P])(h);assert advance(h,n),errors;assert finish(h) and read(h,ptr(st),ptr(out),ptr(diag));st0,o0,d0=st.copy(),out.copy(),diag.copy();hs=[stat(h,1,i) for i in range(8)];assert advance(clone,n) and finish(clone) and read(clone,ptr(st),ptr(out),ptr(diag));assert all(np.array_equal(a,b) for a,b in zip([st0,o0,d0],[st,out,diag]));assert hs==[stat(clone,1,i) for i in range(8)];assert cnt(clone)==0 and not errors,errors
  from hft08_active_guard_connection import ActiveGuardReceiver
  receiver=ActiveGuardReceiver(lib,h,q,full,month,o0);r=receiver.connect(n-1)
  r.update(month=month,quotes=n,closed=int(d0[1]),protected_execution_parity=True,scope='focused original HFT07/HFT09 frozen predicted-side holding fixture; no full protected governor or training')
  results.append(r);print(json.dumps(r),flush=True)
 finally:
  if h:free(h)
  if clone:free(clone)
(W/'hft08_active_guard_receipt.json').write_text(json.dumps(results,indent=2)+'\n')

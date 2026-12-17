"""Full-month original protected fold, using the Coinexx chronological engine.
No sampling by default; caller must supply exact prior cash and acknowledge original fold initialization.
Does not claim an adaptive native-state carry across month boundaries."""
import os,sys,json,time,pathlib,ctypes as C,argparse,hashlib,csv
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[key]='1'
D=pathlib.Path(__file__).resolve().parent;W=D.parent/'runtime/triple_ledger_cumulative';C42=D.parent/'c42/c42'
sys.path[:0]=[str(W),str(C42),str(D.parent/'c55_wu06'),str(D.parent/'hold_wu01'),str(D.parent/'hold_wu03'),str(D.parent/'mt5_baseline'),str(D.parent/'hold_wu04'),str(D.parent/'hold_wu05'),str(D.parent/'native_profit_baseline'),*[str(D.parent/'native_profit_baseline'/u) for u in ('wu02','wu03','wu04','wu09','wu10')],str(D)]
import numpy as np
COINEXX = next(p for p in (D.parent/'coinexx_r9_chronological/src', D.parents[2]/'coinexx_r9_chronological/src') if (p/'coinexx_r9/engine.py').is_file())
sys.path.insert(0,str(COINEXX))
from coinexx_r9.engine import ChronologicalEngine
from run_control import RunControl,atomic_json,scope as restart_scope
sys.path.insert(0,str(D/"speed3"))
from restart_witness import RestartWitness
import forward_ln_v21_trajectory as base
from r132_native_connection import R132Runtime
from fast_exact import install
import v21_training_transport,r132_native_connection,r145_native_connection,ln_fusion_connection
install(v21_training_transport,r132_native_connection,r145_native_connection,ln_fusion_connection)
from protected_port import Protected,Prefix,FastHoldPort
from pipeline import HoldPipeline
from menu_port import Menus
from hft08_active_guard_connection import ActiveGuardReceiver
from entry_bridge import LifecycleEntryBank
from downstream import Downstream
from acceleration import install_native
install_native()
from history_accel import install as history
from v9_exact import install as v9
from v17_accel import install as v17
from r1_accel import install as r1
from r2_accel import install as r2
from r4_memory import install as r4
from v5_accel import install as v5
from r5_basis import install as r5
from frozen_accel import install as frozen
from lgbm_fast import install as lgbm
from r62_state import install as r62
v9();v17();frozen();lgbm();r62()
speed=os.getenv('TL_EXACT_SPEED','0')
if speed in ('1','2','3','4'):
 sys.path.insert(0,str(D/'speed'))
 from install_speed import install as exact_speed
 exact_speed()
 if speed in ('2','3','4'):
  from dispatch_exact import install_scaler
  from v16_exact import install as install_v16
  install_scaler();install_v16()
 if speed=='4':
  sys.path.insert(0,str(D/'speed4'))
  from v9_prefix import install as v9_prefix
  v9_prefix()
  from surface_exact import install as surface_exact
  surface_exact()
# Experimental, kernel-qualified only; never enable implicitly with speed 4.
hazard_opt=os.getenv('TL_HAZARD_EXACT','0')=='1'
if hazard_opt:
 if speed!='4':raise RuntimeError('Hazard experiment requires qualified protected speed-4 configuration')
 sys.path.insert(0,str(D/'speed5'))
 from hazard_exact import install as install_hazard
 install_hazard()
def accel(ns):
 for fn in (history,r2,r4,v5,r1,r5):fn(ns)
 if speed in ('2','3','4'):
  from dispatch_exact import arr as exact_arr
  ns['arr']=exact_arr
 if speed in ('3','4'):
  sys.path.insert(0,str(D/'speed3'))
  from static_exact import install_v10,install_v17,install_v18
  from v5_last import install as install_v5_last
  install_v10(ns['v10']);install_v17(ns['v17']);install_v18(ns['v18']);install_v5_last(ns)
ap=argparse.ArgumentParser()
ap.add_argument('--month',type=int,choices=range(2,10),required=True)
ap.add_argument('--out',type=pathlib.Path,required=True)
ap.add_argument('--chunk',type=int,default=1024)
ap.add_argument('--starting-balance-cents',type=int,default=10000000)
ap.add_argument('--engineering-prefix',type=int)
ap.add_argument('--verify-restart-from',type=pathlib.Path)
args=ap.parse_args()
m=args.month;chunk=args.chunk;OUT=args.out.resolve();OUT.mkdir(parents=True,exist_ok=True)
assert args.starting_balance_cents>0 and chunk>0
if (OUT/'trades.csv').exists():raise SystemExit('Refusing to overwrite a run')
qs=pathlib.Path(os.environ.get('TL_RAW_DIR',str(W.parent/'tl_range05_scratch/raw'))).resolve()/f'month{m:02}.bin'
pin=json.loads((D.parent/'native_profit_baseline/nine_month_tapes.json').read_text())[str(m)]
with qs.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==pin['sha256']
assert qs.stat().st_size==16*pin['quotes']
n=args.engineering_prefix or pin['quotes'];assert 1<n<=pin['quotes']
os.environ['TL_FORWARD_DYNAMIC']='1'
P=C.c_void_p;I=C.c_int
start=time.monotonic();sent=0
source_files=[pathlib.Path(__file__),D/'run_control.py',D/'engine_protected_population.so',D/'ARTIFACT_PINS.json',W/'run_native.py',C42/'forward_ln_v21_trajectory.py',D.parent/'hold_wu03/protected_port.py',D.parent/'hold_wu03/menu_port.py',D.parent/'hold_wu04/entry_bridge.py',D.parent/'hold_wu05/downstream.py']
for folder in (D/'speed',D/'speed3',D/'speed4')+((D/'speed5',) if hazard_opt else ()):
 source_files.extend(x for x in folder.iterdir() if x.is_file() and x.suffix in ('.py','.cpp','.so') and not x.name.startswith('test_'))
scope=restart_scope(D.parent,tape=pin,mode='original_protected_fold',config=dict(month=m,engineering=bool(args.engineering_prefix),fixed_lot=.01,positions=1,capital_cents=args.starting_balance_cents,chunk=chunk,speed=speed,environment={k:os.getenv(k) for k in ("TL_BASELINE_WU10","TL_HFT_BATCH","TL_FORWARD_DYNAMIC","TL_HAZARD_EXACT")}),files=source_files)
witness=RestartWitness(args.verify_restart_from,scope) if args.verify_restart_from else None
if witness and witness.ordinal>n:raise ValueError('Replay target precedes committed frontier')
atomic_json(OUT/'restart_scope.json',scope)
control=RunControl(OUT)
journal=(OUT/'trades.csv').open('w',newline='',buffering=1);cw=csv.writer(journal)
cw.writerow(['id','fill_ordinal','exit_ordinal','side','units_001_lot','entry_ms','exit_ms','entry_price_cents','exit_price_cents','net_cents','balance_cents','quote_gap'])
def flush(lib,h,end,offers):
 global sent
 count=base.ns['bind'](lib,'hg_bl_count',[P])(h);assert count>=sent
 if count>sent:
  a=np.empty((count-sent,12),'i8');assert base.ns['bind'](lib,'hg_bl_copy',[P,I,I,P])(h,sent,len(a),a.ctypes.data)
  assert (a[:,4]==1).all()
  cw.writerows(a.tolist());sent=count
 journal.flush();os.fsync(journal.fileno())
 st=np.empty(11,'f8');assert base.ns['bind'](lib,'hg_bl_state',[P,P])(h,st.ctypes.data);assert st[9]<=1
 r=dict(month=m,received=end,required=pin['quotes'],offers=offers,closed_trades=sent,balance_cents=float(st[0]),max_equity_drawdown_cents=float(st[3]),max_equity_drawdown_pct=float(st[4]),max_open_positions=float(st[9]),elapsed_s=round(time.monotonic()-start,3),full_complete=False,engineering=bool(args.engineering_prefix),initial_balance_cents=args.starting_balance_cents)
 if witness:witness.verify(r,OUT/'trades.csv')
 if witness:r['restart_verified']=witness.verified
 control.checkpoint(r)
 print(json.dumps(r),flush=True)
s=base.S
def patch(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
patch("raw=np.memmap(path,QT,'r')[:n];assert len(raw)==n","raw=np.memmap(path,QT,'r')[:n];assert len(raw)==n;replay=ChronologicalEngine(None)")
patch("q=np.zeros(32 if dynamic else n,QT)","q=np.zeros(n,QT)")
patch("capacity=4 if dynamic else", "capacity=max(16,chunk) if dynamic else")
patch("st=np.array([50000,50000,50000,0,0,50000,1e20,1e20,0,0,0],'f8')","st=np.array([INITIAL,INITIAL,INITIAL,0,0,INITIAL,1e20,1e20,0,0,0],'f8')")
patch('  for j in range(1,n,chunk):\n   end=min(n,j+chunk)','  for block in replay.native_blocks(raw,n,chunk,seed=1):\n   j,end=block.start,block.end')
patch("q[j:end]=raw[j:end];port._times[j:end]=q['t'][j:end]","q[j:end]=block.quotes;port._times[j:end]=q['t'][j:end]")
patch("assert np.all(f==(32 if dynamic else n))","assert np.all(f==n)")
patch("source=source.replace(_v21_bind,'')","source=source.replace(_v21_bind,'')\n_v20_bind=next(line for line in source.splitlines(True) if line.startswith(\" if ENABLE_V8 and os.environ.get('ENABLE_V20')=='1':assert B('hg_aovl_v20_bind'\"))\nsource=source.replace(_v20_bind,'')")
patch(" B('configure_leverage',[F],None)(500.);h=", """ protector=Protected(q,month,capacity);prefix=Prefix(n)
 ho=np.zeros(2,'i4');ha=np.zeros(71,'i1');ht=np.zeros(1,'i1');hp=np.zeros(213,'f4')
 hold_arrays=(ho,ha,ht,hp)
 protector.configure(lib,4,hold_arrays)
 h=""")
patch('ptr(z9),ptr(z9),ptr(mask),0,0,1','ptr(z9),ptr(z9),ptr(mask),2,0,1')
patch('ptr(ef),0.,0.,0.,0,1,1);assert h','ptr(ef),0.,protector.src.weight,protector.src.buffer,13,1,1);assert h')
patch(" try:\n  assert B('cap31_init'", """ corrective=None
 try:
  # Independent original V5 release/watchdog observer. Receives the main
  # native issued side in C++, never a hindsight trade or future schedule.
  protector.configure(lib,1,hold_arrays)
  of=f.copy();op=parent.copy();oscore=scores.copy();ost=st.copy();oo=out.copy();od=diag.copy()
  corrective=B('hg_event_begin',ABI,P)(ptr(q),len(q),len(q),ptr(of),ptr(s),len(of),ptr(off),ptr(empty),ptr(ch),ptr(off),ptr(empty),ptr(z9),ptr(z9),ptr(mask),2,0,1,ptr(ost),ptr(oo),ptr(od),ptr(off),ptr(empty),ptr(ch),ptr(ef),0.,protector.src.weight,protector.src.buffer,13,1,1);assert corrective
  assert B('cap31_init',[P,I,I,P,P,P,P])(corrective,0,0,ptr(oscore),ptr(op),None,ptr(th))
  assert B('cap31_init'""")
patch("  assert B('hg3_native_forward_enable',[P])(h)", """  assert B('hg3_native_forward_enable',[P])(h)
  hold_port=FastHoldPort(lib,h,q,month,prefix=prefix)
  corrective_hold=FastHoldPort(lib,corrective,q,month,prefix=prefix)
  protector.connect(lib,h);protector.connect(lib,corrective)
  assert B('hg_event_online',[P])(h)
  for tag in ('hft_lifecycle','plerci','trail_received','watchdog_received','r03_received'):
   assert B('hg_'+tag+'_enable',[P])(h)
  pipeline=HoldPipeline(lib,h,path,month,n,extended=True)
  menus=Menus(lib,h,protector,hold_port,OUT/f'm{month:02}_{n}_menus',persist=False)
  downstream=Downstream(lib,h,q,month,OUT/f'm{month:02}_{n}_downstream')""")
patch('   result=observer(joint,handle,k,d,t,state,original,dual)','   observer(joint,handle,k,d,t,state,original,dual)\n   result=dual\n   protector.issue(k,d,result,port.source.rows[-1])\n   menus.offer(k,d)')
patch('  r145=R145Runtime(lib,h,q,month,','  r132=R132Runtime(lib,h,q,month)\n  r145=R145Runtime(lib,h,q,month,')
patch("   assert all(r['ready']<d for r in port.latest_records)","   assert not port.latest_records or port.latest_records[-1]['ready']<d")
patch("   for z in range(j,end):port.gap[z]=port.gap[z-1]+int(q['t'][z]-q['t'][z-1]>2000)","   port.gap[j:end]=port.gap[j-1]+np.cumsum(np.diff(q['t'][j-1:end])>2000,dtype=port.gap.dtype)")
patch('     capacity=newcap;growth.append([j,len(q),capacity])',"     oldep,oldentry=protector.ep,protector.entry\n     protector.ep=np.zeros((newcap*2,5),'f4');protector.ep[:len(oldep)]=oldep\n     protector.entry=np.zeros((newcap*2,16),'f4');protector.entry[:len(oldentry)]=oldentry\n     nf=np.full(newcap*2,n,'i4');nf[:len(of)]=of;of=nf\n     nsides=np.tile(np.array([0,1],'i1'),newcap)\n     noff=np.zeros(newcap*2+1,'i4');nps=np.full(newcap,-1,'i1');nps[:len(op)]=op;op=nps\n     nscore=np.zeros((newcap,14),'f4');nscore[:len(oscore)]=oscore;oscore=nscore\n     assert B('hg_bl_pair_grow',[P,P,I]+[P]*7)(corrective,h,newcap*2,ptr(of),ptr(nsides),ptr(noff),ptr(oscore),ptr(op),ptr(protector.ep),ptr(protector.entry)),(j,newcap)\n     capacity=newcap;growth.append([j,len(q),capacity])")
patch("   assert B('hg_event_advance',[P,I])(h,end),(joint.error,bank.error,ns['errors'][-2:])","""   assert B('hg_forward_protected_pair',[P,P,I])(corrective,h,end),(joint.error,bank.error,ns['errors'][-2:],hold_port.error)
   replay.commit_native_block(block)
   if end%(chunk*10)==1 or end==n:menus.advance(end)
   if end==n or (j-1)%max(chunk,8192)==0 or j==1:FLUSH(lib,h,end,bank.count)""")
# Retain original inference and memory; only skip large retrospective reference
# history export, which does not influence native decisions in this replay.
a=s.index('  lane_data={};refs={};proof=None');b=s.index("  if dynamic:assert B('hg3_native_forward_seal'",a)
s=s[:a]+"  lane_data={};proof={}\n"+s[b:]
patch("  if dynamic:out=np.zeros((capacity*2,17),'i8')","  if dynamic:out=np.zeros((capacity*2,17),'i8')\n  oo=np.zeros((capacity*2,17),'i8');assert B('hg_event_finish',[P])(corrective);assert B('hg_event_read',[P,P,P,P])(corrective,ptr(ost),ptr(oo),ptr(od))\n  lane_data['corrective_account']=ost;lane_data['corrective_orders']=oo[:2*bank.count];lane_data['corrective_diag']=od")
patch(" finally:B('hg_event_free',[P],None)(h)"," finally:\n  if corrective:B('hg_event_free',[P],None)(corrective)\n  B('hg_event_free',[P],None)(h)")
patch("  ns=callbacks();port=", "  ns=callbacks();ACCEL(ns);port=")
# Carry the restored original entry specialist into the protected lifecycle.
patch("  bank=ForwardEntryBank(lib,h,capacity,month,ns['v16'],ns['v12'],catalog=catalog)", "  bank=LifecycleEntryBank(lib,h,capacity,month,ns['v16'],ns['v12'],catalog=catalog,port=port,mode=13,weight=4.,source_complete=True,source_separate=True)")
patch("   assert port.source.rows[-1]['original_policy_out'][28]==dual","   assert port.source.rows[-1]['original_policy_out'][28]==original")
patch('   assert dual==original','   assert (dual<0)==(original<0)')
ns=dict(base.ns,Downstream=Downstream,ACCEL=accel,LifecycleEntryBank=LifecycleEntryBank,R132Runtime=R132Runtime,Protected=Protected,Prefix=Prefix,FastHoldPort=FastHoldPort,HoldPipeline=HoldPipeline,Menus=Menus,ActiveGuardReceiver=ActiveGuardReceiver,ENGINE=D/'engine_protected_population.so',OUT=OUT,ChronologicalEngine=ChronologicalEngine,INITIAL=args.starting_balance_cents,FLUSH=flush)
exec(compile(s,'native_forward_hold','exec'),ns)
try:
 r,a,rows,ln=ns['run'](qs,n,chunk)
 r.update(mode='original-protected-fold',profit_weight=4.,native_specialist_mode=13,loss_entry_authority=0,elapsed_s=time.monotonic()-start,initial_balance_cents=args.starting_balance_cents,original_fold_local_initialization=True,engineering=bool(args.engineering_prefix),terminal_open=int(a[4][18]),corrective_terminal_open=int(ln['corrective_diag'][18]))
 if witness and not witness.verified:raise RuntimeError('Prior committed frontier not reached')
 atomic_json(OUT/'receipt.json',r)
 p=json.loads((OUT/'progress.json').read_text());p.update(complete=not args.engineering_prefix,terminal_open=r['terminal_open'],corrective_terminal_open=r['corrective_terminal_open']);atomic_json(OUT/'progress.json',p)
 control.finish(bool(args.engineering_prefix))
 print('ENGINE COMPLETE',m,n,r['entries'],flush=True)
except BaseException as exc:
 control.failed(exc);raise
finally:journal.close()

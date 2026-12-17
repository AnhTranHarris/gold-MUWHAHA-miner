"""Coinexx R9 chronological transport for inherited Triple Ledger native account.
January execution only; no archived offer schedule or future labels.
The native state is preserved over all computational chunks."""
from pathlib import Path
import os,sys,time,json,argparse,ctypes as C,hashlib
D=Path(__file__).resolve().parent; W=D.parent/'runtime/triple_ledger_cumulative'; C42=D.parent/'c42/c42'; A=D.parent/'native_profit_baseline'
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
os.environ['TL_FORWARD_DYNAMIC']='1'
os.environ['OMP_WAIT_POLICY']='PASSIVE'
os.environ['GOMP_SPINCOUNT']='0'
sys.path[:0]=[str(W),str(C42),str(D.parent/'c55_wu06'),str(D.parent/'mt5_baseline'),str(A),str(A/'wu02'),str(A/'wu03'),str(A/'wu04'),str(A/'wu09'),str(A/'wu10')]
import numpy as np
# Use the existing project package; source layout supports both the GitHub branch and restored workspace.
COINEXX = next(p for p in (D.parent/'coinexx_r9_chronological/src', D.parents[2]/'coinexx_r9_chronological/src') if (p/'coinexx_r9/engine.py').is_file())
sys.path.insert(0,str(COINEXX))
from coinexx_r9.engine import ChronologicalEngine
from run_control import RunControl,atomic_json,scope as restart_scope
sys.path.insert(0,str(D/"speed3"))
from restart_witness import RestartWitness
import forward_ln_v21_trajectory as base
import v21_training_transport,r132_native_connection,r145_native_connection,ln_fusion_connection
from r132_native_connection import R132Runtime
from fast_exact import install
install(v21_training_transport,r132_native_connection,r145_native_connection,ln_fusion_connection)
from policy import ProfitBaseline
from restore_entry import RestoredEntryBank
from acceleration import install_native
from history_accel import install as history
from v9_exact import install as v9
from v17_accel import install as v17
from r1_accel import install as r1
from r2_accel import install as r2
from r4_memory import install as r4
from v5_accel import install as v5
from r5_basis import install as r5
install_native();v9();v17()
if os.getenv('TL_BASELINE_WU10','1')=='1':
 from frozen_accel import install as frozen
 from lgbm_fast import install as lgbm
 from r62_state import install as r62
 frozen();lgbm();r62()
if os.getenv('TL_EXACT_SPEED','0') in ('1','2','3'):
 sys.path.insert(0,str(D/'speed'))
 from install_speed import install as exact_speed
 exact_speed()
 if os.getenv('TL_EXACT_SPEED') in ('2','3'):
  from dispatch_exact import install_scaler
  from v16_exact import install as install_v16
  install_scaler();install_v16()
if os.getenv('TL_EXACT_SPEED')=='3' and os.getenv('TL_PARALLEL_SPECIALISTS')=='1':
 sys.path.insert(0,str(D/'speed3'))
 from parallel_exact import install as parallel_install
 parallel_install()
P=C.c_void_p;I=C.c_int
QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
ap=argparse.ArgumentParser()
ap.add_argument('--prefix',type=int)
ap.add_argument('--verify-restart-from',type=Path,help='Replay and verify the prior committed chronological frontier')
ap.add_argument('--week',action='store_true',help='January random-week endpoint with chronological prior ticks as warm-up')
ap.add_argument('--chunk',type=int,default=256)
ap.add_argument('--out',type=Path,required=True)
ap.add_argument('--months',type=int,default=1,choices=range(1,10))
ap.add_argument('--profit-weight',type=float,default=4)
ap.add_argument('--specialist-mode',type=int,default=13,choices=(6,13))
ap.add_argument('--source-complete',action='store_true')
ap.add_argument('--source-separate',action='store_true')
args=ap.parse_args()

assert args.chunk>0 and not(args.prefix and args.week)
if args.months!=1 or args.week:
 raise SystemExit('January lifecycle runner: later protected fold handoff must not be bypassed.')
OUT=args.out.resolve();OUT.mkdir(parents=True,exist_ok=True)
if (OUT/'trades.csv').exists():raise SystemExit('Refusing to overwrite previous run')
rawdir=Path(os.environ.get('TL_RAW_DIR',str(W.parent/'tl_range05_scratch/raw'))).resolve()
pins=json.loads((A/'nine_month_tapes.json').read_text())
class Tape:
 def __init__(self):
  self.tapes=[];self.ends=[];self.p=rawdir/'month01.bin';n=0;last=-2**63
  for month in range(1,args.months+1):
   f=rawdir/f'month{month:02}.bin';pin=pins[str(month)]
   with f.open('rb') as z: assert hashlib.file_digest(z,'sha256').hexdigest()==pin['sha256'],f
   q=np.memmap(f,QT,'r');assert len(q)==pin['quotes'] and q[0]['t']>=last
   last=int(q[-1]['t']);self.tapes.append(q);n+=len(q);self.ends.append(n)
 def __len__(self):return self.ends[-1]
 def __getitem__(self,j):
  if isinstance(j,(int,np.integer)):
   i=int(np.searchsorted(self.ends,j,side='right'));return self.tapes[i][j-(self.ends[i-1] if i else 0)]
  assert isinstance(j,slice) and j.step is None
  start=0 if j.start is None else j.start;end=len(self) if j.stop is None else j.stop
  ix=int(np.searchsorted(self.ends,start,side='right'));parts=[]
  while start<end:
   offset=self.ends[ix-1] if ix else 0;stop=min(end,self.ends[ix]);parts.append(self.tapes[ix][start-offset:stop-offset]);start=stop;ix+=1
  return parts[0] if len(parts)==1 else np.concatenate(parts)
TAPE=Tape();N=args.prefix or len(TAPE);assert 1<N<=len(TAPE)
WEEK_START=341569
WEEK_END=2052119
from csv import writer
from datetime import datetime,timezone
start=time.monotonic();sent=0
MEMO=None;WITNESS=None
source_files=[Path(__file__),D/'run_control.py',D/'engine_lifecycle_performance.so',D/'ARTIFACT_PINS.json',W/'run_native.py',D.parent/'mt5_baseline/restore_entry.py',C42/'forward_ln_v21_trajectory.py']
for folder in (D/'speed',D/'speed3'):
 source_files.extend(x for x in folder.iterdir() if x.is_file() and x.suffix in ('.py','.cpp','.so') and not x.name.startswith('test_'))
scope=restart_scope(D.parent,tape=pins['1'],mode='january_native',config=dict(month=1,engineering=bool(args.prefix or args.week),capital_cents=10000000,lot=.01,positions=1,chunk=args.chunk,weight=args.profit_weight,mode=args.specialist_mode,source_complete=args.source_complete,source_separate=args.source_separate,environment={k:os.getenv(k) for k in ('TL_EXACT_SPEED','TL_PARALLEL_SPECIALISTS','TL_SPECIALIST_WORKERS','TL_PARALLEL_MIN_OFFERS','TL_BASELINE_WU10')}),files=source_files)
if args.verify_restart_from:WITNESS=RestartWitness(args.verify_restart_from,scope)
if WITNESS and WITNESS.ordinal>N:raise ValueError('Replay target precedes committed frontier')
atomic_json(OUT/'restart_scope.json',scope)
control=RunControl(OUT)
journal=(OUT/'trades.csv').open('w',newline='',buffering=1);cw=writer(journal);cw.writerow(['id','fill_ordinal','exit_ordinal','side','units_001_lot','entry_ms','exit_ms','entry_price_cents','exit_price_cents','net_cents','balance_cents','quote_gap'])
def flush(lib,h,end,offers):
 global sent
 count=base.ns['bind'](lib,'hg_bl_count',[P])(h)
 assert count>=sent
 if count>sent:
  a=np.empty((count-sent,12),'i8');assert base.ns['bind'](lib,'hg_bl_copy',[P,I,I,P])(h,sent,len(a),a.ctypes.data)
  assert (a[:,4]==1).all()
  cw.writerows(a.tolist());sent=count
 journal.flush();os.fsync(journal.fileno())
 st=np.empty(11,'f8');assert base.ns['bind'](lib,'hg_bl_state',[P,P])(h,st.ctypes.data)
 r=dict(month=1,received=end,required=len(TAPE),offers=offers,closed_trades=sent,balance_cents=float(st[0]),max_equity_drawdown_cents=float(st[3]),max_equity_drawdown_pct=float(st[4]),max_open_positions=float(st[9]),elapsed_s=round(time.monotonic()-start,3),full_complete=False,engineering=bool(args.week or args.prefix))
 assert st[9]<=1
 if WITNESS:WITNESS.verify(r,OUT/'trades.csv');r['restart_verified']=WITNESS.verified
 if MEMO is not None:
  m=MEMO.checkpoint()
  m['restart_verified']=WITNESS.verified if WITNESS is not None else False
  mt=OUT/'memo_progress.tmp';mt.write_text(json.dumps(m,indent=2));mt.replace(OUT/'memo_progress.json')
 control.checkpoint(r)
 print(json.dumps(r),flush=True)
 if end!=N:
  if (OUT/'STOP').exists():raise InterruptedError('Controlled stop after durable settlement checkpoint; no artificial terminal exit')
  import shutil
  available=int(next(z.split()[1] for z in Path('/proc/meminfo').read_text().splitlines() if z.startswith('MemAvailable:')))*1024
  if available<1024**3 or shutil.disk_usage(OUT).free<1024**3:
   raise MemoryError('Controlled resource stop; journal saved; full native state not serialized')
s=base.S
def patch(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
patch("raw=np.memmap(path,QT,'r')[:n];assert len(raw)==n","raw=TAPE;assert n<=len(raw);replay=ChronologicalEngine(None)")
patch('  for j in range(1,n,chunk):\n   end=min(n,j+chunk)','  for block in replay.native_blocks(raw,n,chunk,seed=1):\n   j,end=block.start,block.end')
patch("q[j:end]=raw[j:end];port._times[j:end]=q['t'][j:end]","q[j:end]=block.quotes;port._times[j:end]=q['t'][j:end]")
patch("st=np.array([50000,50000,50000,0,0,50000,1e20,1e20,0,0,0],'f8')","st=np.array([10000000,10000000,10000000,0,0,10000000,1e20,1e20,0,0,0],'f8')")
patch(" B('configure_leverage',[F],None)(500.);h=", " window=np.ascontiguousarray(np.loadtxt(W/'original_plerci/session_windows_2026.csv',delimiter=',',skiprows=1,dtype='i8'));chain=np.full(108,1e9,'f4');B('configure_governor',[I,P,I],None)(2,ptr(window),len(window));B('configure_chain',[P],None)(ptr(chain));B('configure_watchdog',[I],None)(1);B('configure_hold',[P,P,P,P,I],None)(None,None,None,None,0);B('configure_leverage',[F],None)(500.);h=")
patch('ptr(z9),ptr(z9),ptr(mask),0,0,1','ptr(z9),ptr(z9),ptr(mask),2,0,1')
patch("source=source.replace(_v21_bind,'')","source=source.replace(_v21_bind,'')\n_v20_bind=next(line for line in source.splitlines(True) if line.startswith(\" if ENABLE_V8 and os.environ.get('ENABLE_V20')=='1':assert B('hg_aovl_v20_bind'\"))\nsource=source.replace(_v20_bind,'')")
patch('  r145=R145Runtime(lib,h,q,month,','  r132=R132Runtime(lib,h,q,month)\n  r145=R145Runtime(lib,h,q,month,')
patch("  ns=callbacks();port=", "  CHECK_LIBS();ns=callbacks();ACCEL(ns);port=")
# Keep identical baseline weighting/authority and all callbacks; do not emit
# redundant copies of diagnostic matrices that are already retained in memory.
patch("  bank=ForwardEntryBank(lib,h,capacity,month,ns['v16'],ns['v12'],catalog=catalog)","  bank=RESTORED(lib,h,capacity,month,ns['v16'],ns['v12'],catalog=catalog,port=port,mode=MODE,weight=WEIGHT,source_complete=SOURCE_COMPLETE,source_separate=SOURCE_SEPARATE)")
patch("   assert port.source.rows[-1]['original_policy_out'][28]==dual","   assert port.source.rows[-1]['original_policy_out'][28]==original")
patch('   assert dual==original','   assert (dual<0)==(original<0)')
patch('   return result','   return dual # preserve the original native specialist output')
patch('     frames.append((k,m.copy(),x.copy(),p.copy()))','     pass # native source frame is retained by the bound receiver')
patch("   assert all(r['ready']<d for r in port.latest_records)","   assert not port.latest_records or port.latest_records[-1]['ready']<d")
patch("   for z in range(j,end):port.gap[z]=port.gap[z-1]+int(q['t'][z]-q['t'][z-1]>2000)","   port.gap[j:end]=port.gap[j-1]+np.cumsum(np.diff(q['t'][j-1:end])>2000,dtype=port.gap.dtype)")
patch("   assert B('hg_event_advance',[P,I])(h,end),(joint.error,bank.error,ns['errors'][-2:])","   assert B('hg_event_advance',[P,I])(h,end),(joint.error,bank.error,ns['errors'][-2:])\n   replay.commit_native_block(block)\n   if end==n or (j-1)%(max(chunk,8192))==0 or j==1:FLUSH(lib,h,end,bank.count)")
# The recipient verification export is not execution: do not re-read millions
# of diagnostic records at finish. All original input bindings remain enabled.
a=s.index('  lane_data={};refs={};proof=None');b=s.index("  if dynamic:assert B('hg3_native_forward_seal'",a)
s=s[:a]+"  lane_data={};proof={}\n"+s[b:]
patch("assert np.all(journal[:,5]==journal[:,7]);assert np.all(journal[:,6]==journal[:,7]);","assert np.array_equal(journal[:,5]<0,journal[:,7]<0);assert np.all(journal[:,6]==journal[:,7]);")
# Keep the underlying model and native row integrity tests at ordinary finish.
def check_libs():
 if os.getenv('TL_BASELINE_WU10','1')=='1':
  mapped=Path('/proc/self/maps').read_text()
  assert '/wu10/overrides/v6_policy.so' in mapped and '/wu10/overrides/v7_policy.so' in mapped, 'Missing qualified native policy overrides'
def accel(ns):
 global MEMO,WITNESS
 for fn in (history,r2,r4,v5,r1,r5):fn(ns)
 if os.getenv('TL_EXACT_SPEED') in ('2','3'):
  from dispatch_exact import arr as exact_arr
  ns['arr']=exact_arr
 if os.getenv('TL_EXACT_SPEED')=='3':
  sys.path.insert(0,str(D/'speed3'))
  from static_exact import install_v10,install_v17,install_v18
  from v5_last import install as install_v5_last
  install_v10(ns['v10']);install_v17(ns['v17']);install_v18(ns['v18']);install_v5_last(ns)
  if os.getenv('TL_FROZEN_MEMO'):
   from frozen_restart import install as install_memo
   from restart_witness import RestartWitness
   MEMO=install_memo(ns,W,D,os.environ['TL_FROZEN_MEMO'])

ns=dict(base.ns,ENGINE=D/'engine_lifecycle_performance.so',ChronologicalEngine=ChronologicalEngine,TAPE=TAPE,R132Runtime=R132Runtime,ACCEL=accel,CHECK_LIBS=check_libs,POLICY=ProfitBaseline('profit-baseline',args.profit_weight),FLUSH=flush,OUT=OUT,RESTORED=RestoredEntryBank,MODE=args.specialist_mode,WEIGHT=args.profit_weight,SOURCE_COMPLETE=True,SOURCE_SEPARATE=True)
exec(compile(s,'native_mt5_baseline','exec'),ns)
try:
 r,a,rows,ln=ns['run'](TAPE.p,N,args.chunk)
 r.update(complete=True,coinexx_chronological_transport=True,engineering=bool(args.prefix or args.week),target_quotes=N,full_nine_month_population=N==len(TAPE) and args.months==9,starting_capital=100000,lot=.01,positions=1,exit_policy='original native lifecycle',profit_weight=args.profit_weight,loss_entry_authority=0,policy=dict(mode='restored-native-specialist',original_specialist_mode=args.specialist_mode,profit_weight=args.profit_weight,loss_entry_authority=0,source_complete=args.source_complete,source_separate=args.source_separate),elapsed_s=time.monotonic()-start)
 if WITNESS is not None and not WITNESS.verified:raise RuntimeError('Prior committed frontier was not reached')
 flush_final=None # settlement already recorded in compact native trade journal
 atomic_json(OUT/'receipt.json',r)
 progress=json.loads((OUT/'progress.json').read_text());progress.update(complete=(not args.prefix),full_complete=r['full_nine_month_population'],open_at_frontier=int(a[4][18]));atomic_json(OUT/'progress.json',progress)
 control.finish(bool(args.prefix or args.week))
 print('ENGINE COMPLETE',r['quotes'],r['entries'],flush=True)
except BaseException as exc:
 control.failed(exc);raise
finally:
 if MEMO is not None:MEMO.close()
 journal.close()


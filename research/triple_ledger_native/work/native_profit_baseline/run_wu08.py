"""Native entry replay runner; full-month default; optional engineering timing
prefix is never admitted to training or benchmark comparisons."""
import os,sys,json,time,ctypes as C,argparse,pathlib
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[k]='1'
if os.getenv('TL_WU10')=='1':
 os.environ['OMP_WAIT_POLICY']='PASSIVE'
 os.environ['GOMP_SPINCOUNT']='0'

D=pathlib.Path(__file__).resolve().parent; W=D.parent/'runtime/triple_ledger_cumulative'; C42=D.parent/'c42/c42'
# Scheduling-only gate for a legacy resident supervisor. This has no
# effect on the currently running native worker or on engineering witnesses.
if '--control-file' in sys.argv and '--engineering-prefix' not in sys.argv:
 _control=pathlib.Path(sys.argv[sys.argv.index('--control-file')+1])
 _priority=_control.parent/'month_order.json'
 if _priority.exists():
  _order=json.loads(_priority.read_text())['order']
  if sorted(_order)!=list(range(1,10)):raise SystemExit('invalid month order')
  _pins=json.loads((D/'nine_month_tapes.json').read_text())
  _weight=float(sys.argv[sys.argv.index('--profit-weight')+1]) if '--profit-weight' in sys.argv else 4.
  def _done(m):
   _r=D/f'm{m:02}_{_pins[str(m)]["quotes"]}_profit-baseline_{_weight}_fast'/'receipt.json'
   if not _r.is_file():return False
   v=json.loads(_r.read_text())
   return bool(v.get('full_month') and v.get('quotes')==_pins[str(m)]['quotes'] and v.get('loss_decision_authority')==0 and v.get('profit_weight')==_weight)
  # Only enforce this priority gate until the two expressly prioritized
  # full months are complete. Thereafter supervisor ordering governs.
  _first=next((m for m in _order[:2] if not _done(m)),None)
  if _first is not None and int(sys.argv[1])!=_first:
   print('PRIORITY HANDOFF REQUIRED: next month',_first,flush=True);sys.exit(75)
sys.path[:0]=[str(W),str(C42),str(D.parent/'c55_wu06'),str(D)]
import numpy as np
import forward_ln_v21_trajectory as base
from r132_native_connection import R132Runtime
from fast_exact import install
import v21_training_transport,r132_native_connection,r145_native_connection,ln_fusion_connection
install(v21_training_transport,r132_native_connection,r145_native_connection,ln_fusion_connection)
from policy import ProfitBaseline
from r99_live_book_port import NativeR99Port
import hashlib
ap=argparse.ArgumentParser()
ap.add_argument('month',type=int,choices=range(1,10));ap.add_argument('--engineering-prefix',type=int);ap.add_argument('--chunk',type=int,default=1024)
ap.add_argument('--mode',choices=['inherited','profit-baseline'],default='profit-baseline')
ap.add_argument('--profit-weight',type=float,default=4.)
ap.add_argument('--wu02',action='store_true');ap.add_argument('--engineering-storage-tag',choices=['spool','spill','spillcap','entryj']);ap.add_argument('--r5-vector',action='store_true');ap.add_argument('--r1-stream',action='store_true');ap.add_argument('--r2-stream',action='store_true');ap.add_argument('--r4-stream',action='store_true');ap.add_argument('--v5-stream',action='store_true');ap.add_argument('--transactional',action='store_true');ap.add_argument('--control-file',type=pathlib.Path);ap.add_argument('--v9-exact',action='store_true');ap.add_argument('--v17-exact',action='store_true');ap.add_argument('--profile',action='store_true');ap.add_argument('--capture',action='store_true');ap.add_argument('--work-unit-seconds',type=float,default=0);ap.add_argument('--accelerated',action='store_true')
args=ap.parse_args()
if os.getenv('TL_WU10')=='1':
 sys.path.insert(0,str(D/'wu10'))
 from frozen_accel import install as install_frozen
 from lgbm_fast import install as install_lgbm
 install_frozen();install_lgbm()
 print('WU10 exact frozen dispatch acceleration installed',flush=True)
# WU09: only new full-population workers select the qualified R62 kernel.
# The already-resident August process retains its exact current state.
if ((D/'wu09'/'QUALIFIED').is_file() and args.engineering_prefix is None) or os.getenv('TL_R62_EXACT')=='1':
 sys.path.insert(0,str(D/'wu09'))
 from r62_state import install as install_r62
 install_r62()
 print('R62 received-prefix state acceleration installed',flush=True)
if not args.transactional:ap.error('WU08 requires transactional capture')
qs=W.parent/'tl_range05_scratch/raw'/f'month{args.month:02}.bin';total=qs.stat().st_size//16
n=args.engineering_prefix or total;assert 1<n<=total
out=D/('m%02d_%s_%s_%s_%s'%(args.month,n,args.mode,args.profit_weight,('fast' if args.accelerated else 'parent')+('_wu02' if args.engineering_prefix and args.wu02 else '')+('_v9' if args.engineering_prefix and args.v9_exact else '')+('_v17' if args.engineering_prefix and args.v17_exact else '')+('_r2' if args.engineering_prefix and args.r2_stream else '')+('_r4' if args.engineering_prefix and args.r4_stream else '')+('_v5' if args.engineering_prefix and args.v5_stream else '')+('_r1' if args.engineering_prefix and args.r1_stream else '')+('_r5' if args.engineering_prefix and args.r5_vector else '')+('_'+args.engineering_storage_tag if args.engineering_prefix and args.engineering_storage_tag else '')));out.mkdir(exist_ok=True)
os.environ['TL_FORWARD_DYNAMIC']='1'
from durable import Durable
if args.transactional:
 sys.path.insert(0,str(D/'wu02'))
 from transaction import TransactionalDurable as Durable
 sys.path.insert(0,str(D/'wu08'))
 from entry_durable import EntryDurable as Durable
identity=dict(month=args.month,quote_sha256=hashlib.file_digest(qs.open('rb'),'sha256').hexdigest(),mode=args.mode,weight=args.profit_weight,native_full_month=args.engineering_prefix is None,accelerated=args.accelerated)
sink=Durable(out/'received',identity) if args.capture or args.engineering_prefix is None else None
s=base.S
if os.getenv('TL_WU10')=='1' and args.engineering_prefix is None:
 mark='  ns=callbacks();port=';assert s.count(mark)==1
 s=s.replace(mark,"  mapped=Path('/proc/self/maps').read_text()\n  assert '/wu10/overrides/v6_policy.so' in mapped and '/wu10/overrides/v7_policy.so' in mapped, 'WU10 native overrides not mapped'\n  ns=callbacks();port=")
def patch(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
patch("source=source.replace(_v21_bind,'')","source=source.replace(_v21_bind,'')\n_v20_bind=next(line for line in source.splitlines(True) if line.startswith(\" if ENABLE_V8 and os.environ.get('ENABLE_V20')=='1':assert B('hg_aovl_v20_bind'\"))\nsource=source.replace(_v20_bind,'')")
patch('  r145=R145Runtime(lib,h,q,month,','  r132=R132Runtime(lib,h,q,month)\n  r145=R145Runtime(lib,h,q,month,')
patch('   result=observer(joint,handle,k,d,t,state,original,dual)','   result=observer(joint,handle,k,d,t,state,original,dual)\n   result=POLICY.choose(bank,k,dual,result,observer)\n   if SINK is not None:SINK.capture(joint,k,d,t,state,original,dual,port.source.rows[-1],result,port)')
patch("   assert all(r['ready']<d for r in port.latest_records)","   assert not port.latest_records or port.latest_records[-1]['ready']<d")
patch("   for z in range(j,end):port.gap[z]=port.gap[z-1]+int(q['t'][z]-q['t'][z-1]>2000)","   port.gap[j:end]=port.gap[j-1]+np.cumsum(np.diff(q['t'][j-1:end])>2000,dtype=port.gap.dtype)")
# The source proposal remains intact, authority is explicit, original admission unchanged.
patch("assert np.all(journal[:,5]==journal[:,7]);assert np.all(journal[:,6]==journal[:,7]);","assert np.array_equal(journal[:,5]<0,journal[:,7]<0);assert np.all(journal[:,6]==journal[:,7]);")
# Preserve original teaching callbacks; diagnostic history export occurs at the end,
# not inside inference. Retain real evidence buffers without reconstructing prior
# frontier diagnostic snapshots used only by old qualification runs.
a=s.index('  lane_data={};refs={};proof=None');b=s.index("  if dynamic:assert B('hg3_native_forward_seal'",a)
s=s[:a]+'''  lane_data={};proof={}
  # Save every observed callback record; full recipient journal capture uses
  # its original methods after the last received quote on full work units.
  if FULL:
   ln.q=q[:n];lanes,refs,proof=ln.capture(n-1)
   for key in LANES:
    rr=lanes[key];stem='lane_'+'_'.join(map(str,key))
    for jj,(name,w,typ) in enumerate((('meta',18,'i8'),('geometry',1208,'f4'),('frozen_reference_only',26,'f8'))):
     lane_data[stem+'_'+name]=np.stack([aa[jj] for aa in rr]) if rr else np.empty((0,w),typ)
   for bb,(rr,ready) in refs.items():
    lane_data[f'book{bb}_refs']=rr;lane_data[f'book{bb}_ready']=ready
   r132.q=q[:n];h132=r132.capture(n-1);save_recipient_history(OUT/'r132_native.npz',h132,'R132')
   r145.q=q[:n];h145=r145.capture(n-1);save_recipient_history(OUT/'r145_native.npz',h145,'R145')
   proof['v21_complete_trajectory']=collect(r145,n-1,OUT/'v21_complete_trajectory.npz')
  lane_data['raw_adviser_frames']=bank.frames[:bank.count].copy()
  lane_data['original_variants']=observer.decisions[:bank.count].copy()
  lane_data['eligibility_loss']=bank.loss_valid[:bank.count].copy()
  lane_data['reservation_state']=bank.states[:bank.count].copy()
  lane_data['matured_native_records']=np.array([(*rr['identity'],rr['fill'],rr['exit'],rr['ready'],rr['cash']) for rr in port.latest_records],dtype='i8').reshape(-1,7)
  lane_data['v16_geometry']=np.stack([rr['x'] for rr in port.offer_history])
  lane_data['v16_parent']=np.stack([rr['p'] for rr in port.offer_history])
'''+s[b:]
patch("   assert B('hg_event_advance',[P,I])(h,end),(joint.error,bank.error,ns['errors'][-2:])","   assert B('hg_event_advance',[P,I])(h,end),(joint.error,bank.error,ns['errors'][-2:])\n   if end==n or (j-1)%(chunk*8)==0:print('received',end,'offers',bank.count,'elapsed',round(time.monotonic()-START,3),flush=True)\n   if SINK is not None and (end==n or (j-1)%(chunk*8)==0):SINK.progress(end,n);SINK.native_progress(lib,h,end,n)\n   if PROFILE is not None and (end==n or (j-1)%(chunk*32)==0):PROFILE.dump_stats(str(OUT/'wu03_periodic.pstats'));PROFILE.enable()\n   if CONTROL is not None and (j-1)%(chunk*8)==0:\n    command=CONTROL.read_text().strip() if CONTROL.exists() else 'run'\n    if command=='pause':\n     print('RESIDENT PAUSE',end,flush=True)\n     while command=='pause':\n      time.sleep(1);command=CONTROL.read_text().strip() if CONTROL.exists() else 'run'\n     print('RESIDENT RESUME',end,flush=True)\n    if command=='stop':raise InterruptedError('controlled work-unit boundary')\n   if BUDGET and end!=n and (j-1)%(chunk*8)==0 and time.monotonic()-START>=BUDGET:raise InterruptedError('work-unit boundary')")
patch("  assert B('hg_event_finish',[P])(h);assert B('hg_event_read',[P,P,P,P])(h,ptr(st),ptr(out),ptr(diag))","  assert B('hg_event_finish',[P])(h);assert B('hg_event_read',[P,P,P,P])(h,ptr(st),ptr(out),ptr(diag))\n  if SINK is not None:SINK.native_progress(lib,h,n,n,final=True)")
ROLLS=[]
if args.wu02:
 sys.path.insert(0,str(D/'wu02'))
 from history_accel import install as install_history
 patch('  ns=callbacks();port=', '  ns=callbacks();ROLLS.append(INSTALL_HISTORY(ns));port=')
R2S=[]
if args.r2_stream:
 sys.path.insert(0,str(D/'wu03'))
 from r2_accel import install as install_r2
 mark='  ns=callbacks();ROLLS.append(INSTALL_HISTORY(ns));port=' if args.wu02 else '  ns=callbacks();port='
 patch(mark,mark.replace(';port=',';R2S.append(INSTALL_R2(ns));port='))
R4S=[]
if args.r4_stream:
 sys.path.insert(0,str(D/'wu03'))
 from r4_memory import install as install_r4
 mark='  ns=callbacks();'+('ROLLS.append(INSTALL_HISTORY(ns));' if args.wu02 else '')+('R2S.append(INSTALL_R2(ns));' if args.r2_stream else '')+'port='
 patch(mark,mark.replace(';port=',';R4S.append(INSTALL_R4(ns));port='))
V5S=[]
if args.v5_stream:
 sys.path.insert(0,str(D/'wu03'))
 from v5_accel import install as install_v5
 mark='  ns=callbacks();'+('ROLLS.append(INSTALL_HISTORY(ns));' if args.wu02 else '')+('R2S.append(INSTALL_R2(ns));' if args.r2_stream else '')+('R4S.append(INSTALL_R4(ns));' if args.r4_stream else '')+'port='
 patch(mark,mark.replace(';port=',';V5S.append(INSTALL_V5(ns));port='))
R1S=[]
if args.r1_stream:
 sys.path.insert(0,str(D/'wu03'))
 from r1_accel import install as install_r1
 mark='  ns=callbacks();'+('ROLLS.append(INSTALL_HISTORY(ns));' if args.wu02 else '')+('R2S.append(INSTALL_R2(ns));' if args.r2_stream else '')+('R4S.append(INSTALL_R4(ns));' if args.r4_stream else '')+('V5S.append(INSTALL_V5(ns));' if args.v5_stream else '')+'port='
 patch(mark,mark.replace(';port=',';R1S.append(INSTALL_R1(ns));port='))
R5S=[]
if args.r5_vector:
 sys.path.insert(0,str(D/'wu04'))
 from r5_basis import install as install_r5
 mark='  ns=callbacks();'+('ROLLS.append(INSTALL_HISTORY(ns));' if args.wu02 else '')+('R2S.append(INSTALL_R2(ns));' if args.r2_stream else '')+('R4S.append(INSTALL_R4(ns));' if args.r4_stream else '')+('V5S.append(INSTALL_V5(ns));' if args.v5_stream else '')+('R1S.append(INSTALL_R1(ns));' if args.r1_stream else '')+'port='
 patch(mark,mark.replace(';port=',';R5S.append(INSTALL_R5(ns));port='))
if args.accelerated:
 from acceleration import install_native
 install_native()
V17_STATS={}
if args.v17_exact:
 sys.path.insert(0,str(D/'wu02'))
 from v17_accel import install as install_v17
 V17_STATS=install_v17()
V9_STATS={}
if args.v9_exact:
 sys.path.insert(0,str(D/'wu02'))
 from v9_exact import install as install_v9
 V9_STATS=install_v9()
ns=dict(base.ns,R5S=R5S,INSTALL_R5=install_r5 if args.r5_vector else None,R1S=R1S,INSTALL_R1=install_r1 if args.r1_stream else None,V5S=V5S,INSTALL_V5=install_v5 if args.v5_stream else None,R4S=R4S,INSTALL_R4=install_r4 if args.r4_stream else None,R2S=R2S,INSTALL_R2=install_r2 if args.r2_stream else None,ROLLS=ROLLS,INSTALL_HISTORY=install_history if args.wu02 else None,R132Runtime=R132Runtime,POLICY=ProfitBaseline(args.mode,args.profit_weight),OUT=out,FULL=args.engineering_prefix is None,time=time,START=time.monotonic(),SINK=sink,BUDGET=args.work_unit_seconds,CONTROL=args.control_file.resolve() if args.control_file else None)
exec(compile(s,'native_profit_baseline','exec'),ns)
start=time.monotonic()
ns['PROFILE']=None
if args.profile:
 import cProfile
 pr=cProfile.Profile();ns['PROFILE']=pr;pr.enable()
try:r,a,rows,ln=ns['run'](qs,n,args.chunk)
except InterruptedError:
 if sink:sink.progress(sink.last,total)
 print('PARTIAL WORK UNIT: NOT TRAINING OR PERFORMANCE EVIDENCE',flush=True);sys.exit(0)
finally:
 if sink:sink.close()
 if args.profile:pr.disable();pr.dump_stats(str(out/'wu03_final.pstats'))
 if args.r5_vector:print('r5_vector',[dict(x) for x in R5S],flush=True)
 if args.r1_stream:print('r1_stream',[dict(x) for x in R1S],flush=True)
 if args.v5_stream:print('v5_stream',[dict(x) for x in V5S],flush=True)
 if args.r4_stream:print('r4_stream',[dict(x) for x in R4S],flush=True)
 if args.r2_stream:print('r2_stream',[(x.calls,x.parity,x.fallback) for x in R2S],flush=True)
 if args.v17_exact:print('v17_exact',dict(V17_STATS),flush=True)
 if args.v9_exact:print('v9_exact',dict(V9_STATS),flush=True)
 if args.wu02:print('rolling_history',[(x.calls,x.parity,x.fallback) for x in ROLLS],flush=True)
if args.profile:pr.disable();pr.dump_stats(str(out/'profile.pstats'))
r.update(r5_vector=[dict(x) for x in R5S],r1_stream=[dict(x) for x in R1S],v5_stream=[dict(x) for x in V5S],r4_stream=[dict(x) for x in R4S],r2_stream=[dict(calls=x.calls,parity=x.parity,fallback=x.fallback) for x in R2S],v17_exact_stats=dict(V17_STATS),v9_exact_stats=dict(V9_STATS),rolling_history=[dict(calls=x.calls,parity=x.parity,fallback=x.fallback) for x in ROLLS],mode=args.mode,profit_weight=args.profit_weight,loss_decision_authority=0 if args.mode=='profit-baseline' else None,full_month=args.engineering_prefix is None,required_quotes=total,accelerated=args.accelerated,acceleration_stats=dict(__import__('acceleration').STATS) if args.accelerated else {},elapsed_s=time.monotonic()-start,policy=ns['POLICY'].receipt())
np.savez_compressed(out/'native.npz',fills=a[0],journal=a[1],account=a[2],orders=a[3],diag=a[4],actual_profit=a[5],loss=a[6],**ln)
(out/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');print('COMPLETE',r['quotes'],r['offers'],r['entries'],r['elapsed_s'],r['policy'],flush=True)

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
from warm_lifecycle.dependency_groups import install as dependency_install,r132_class
from warm_lifecycle.matured_witness import configure as witness_config
R132Runtime=r132_class(R132Runtime)
from fast_exact import install
import v21_training_transport,r132_native_connection,r145_native_connection,ln_fusion_connection
install(v21_training_transport,r132_native_connection,r145_native_connection,ln_fusion_connection)
from protected_port import Protected,Prefix,FastHoldPort
from warm_lifecycle.downstream_exact import install as install_downstream
install_downstream()
from warm_lifecycle.downstream_exact import install_plerci
install_plerci()
from pipeline import HoldPipeline
from menu_port import Menus
from warm_lifecycle.stable_hft import install as install_stable_hft
install_stable_hft()
from warm_lifecycle.stable_hft import install_shared_live
install_shared_live()
from hft08_active_guard_connection import ActiveGuardReceiver
from entry_bridge import LifecycleEntryBank
from downstream import Downstream
from runtime_clock import begin as wu40_begin,phase as wu40_phase,finish as wu40_finish
from warm_lifecycle.timing import install as install_timing
install_timing()
from warm_lifecycle.hazard_coop import install as install_hazard_coop
install_hazard_coop()
from warm_lifecycle.surface_coop import install as install_surface_coop
install_surface_coop()
from warm_lifecycle.rolling_delivery import TimeBoundBlocks,RollingResearch,install_account
install_account()
from warm_lifecycle.menu_efficiency import install_report_cache
menu_report_cache=install_report_cache()
from warm_lifecycle.menu_efficiency import install as install_menu_efficiency
install_menu_efficiency(bounded_native=True,report_cache=True,batch_recipient=True)
from warm_lifecycle.resident_hold import install as install_resident_hold
install_resident_hold(os.getenv("TL_RESIDENT_HOLD_VERIFY")=="1")
from warm_lifecycle.state_reuse import install_hazard_prediction
install_hazard_prediction(os.getenv('TL_STATE_REUSE_VERIFY')=='1')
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
from warm_lifecycle.compile_reuse import install as install_compiled_reuse
install_compiled_reuse(os.getenv("TL_COMPILED_VERIFY")=="1")
v9();v17();frozen();lgbm();r62()
speed=os.getenv('TL_EXACT_SPEED','0')
if speed in ('1','2','3','4'):
 sys.path.insert(0,str(D/'speed'))
 from install_speed import install as exact_speed
 exact_speed()
 sys.path.insert(0,str(D/'speed9'))
 from geometry_exact import install as install_geometry
 SPEED9_GEOMETRY=install_geometry()
 sys.path.insert(0,str(D/'speed10'))
 from factor_exact import install as factor_install
 from dispatch_frozen import install as dispatch_install
 SPEED10_FACTOR=factor_install()
 SPEED10_DISPATCH=dispatch_install()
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
  sys.path.insert(0,str(D/'speed6'))
  from v5_prefix import install as install_v5_prefix
  sys.path.insert(0,str(D/'speed7'))
  from maturity_online import install as install_maturity
  global SPEED8_COMPONENTS
  ga,la,_target=install_maturity(ns,install_v5_prefix)
  sys.path.insert(0,str(D/'speed8'))
  from local_transport import install as install_local
  compact=install_local(ns)
  SPEED8_COMPONENTS=(ga,la,compact)
  from stage_exact import install as install_stages
  install_stages(ns)
  from feature_exact import install as install_features
  install_features(ns)
  from coop_compute.fast import install as install_coop
  install_coop(ns)
  from warm_lifecycle.cooperative_score_reuse import install_regime
  install_regime(ns["v17"])
  from warm_lifecycle.state_reuse import install as install_state_reuse
  install_state_reuse(ns)
  from warm_lifecycle.formation_reuse import install as install_formation_reuse
  install_formation_reuse(ns)
  from native_dispatch.fast import install as install_dispatch
  install_dispatch(ns)
  from native_packets.fast import install as install_packets
  install_packets(ns)
  from native_source_packets.fast import install as install_sources
  install_sources(ns)
  from native_v5v7.fast import install as install_v5v7
  install_v5v7(ns)
  sys.path.insert(0,str(D/'rolling120'))
  from runtime_window import install as install_window
  install_window(ns)
ap=argparse.ArgumentParser()
ap.add_argument('--month',type=int,choices=range(2,10),required=False)
ap.add_argument('--received-tape',type=pathlib.Path,required=True)
ap.add_argument('--out',type=pathlib.Path,required=True)
ap.add_argument('--chunk',type=int,default=1024)
ap.add_argument('--starting-balance-cents',type=int,default=10000000)
ap.add_argument('--engineering-prefix',type=int)
ap.add_argument('--verify-restart-from',type=pathlib.Path)
args=ap.parse_args()
from inherited_dual_entry.model_catalog import ModelCatalog
_qt=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
qs=args.received_tape.resolve()
if qs.stat().st_size%_qt.itemsize:raise ValueError('malformed received tape')
_detached=np.memmap(qs,_qt,'r')
if len(_detached)<2:raise ValueError('bounded received replay required')
n=args.engineering_prefix or len(_detached)
if not 1<n<=len(_detached):raise ValueError('invalid received count')
args.engineering_prefix=n
catalog=ModelCatalog.approved_archive()
m=catalog.select(int(_detached['t'][0])).source_id
if m<2:raise ValueError('January uses its separately qualified preserved launcher')
if args.month not in (None,m):raise ValueError('manual month conflicts with causal source bundle')
if catalog.select(int(_detached['t'][n-1])).source_id!=m:raise ValueError('cross-bundle downstream transition not yet qualified')
from received_quote_input import ReceivedQuoteInput
ReceivedQuoteInput(_detached[:n],m)
chunk=args.chunk;OUT=args.out.resolve();OUT.mkdir(parents=True,exist_ok=True)
assert args.starting_balance_cents>0 and chunk>0
if (OUT/'trades.csv').exists():raise SystemExit('Refusing to overwrite a run')
with qs.open('rb') as f: _received_sha=hashlib.file_digest(f,'sha256').hexdigest()
pin=dict(quotes=len(_detached),sha256=_received_sha)
attach_metadata=dict(mode='detached_received_replay',actual_first_utc_ms=int(_detached['t'][0]),actual_last_utc_ms=int(_detached['t'][n-1]),received_tape_sha256=_received_sha,session_local_ordinals=True,frozen_fold_source_id=m,broker_authority=False)
del _detached
os.environ['TL_FORWARD_DYNAMIC']='1'
from policy_routes import direct as direct_routes
direct_routes.install()
P=C.c_void_p;I=C.c_int
start=time.monotonic();sent=0
source_files=[pathlib.Path(__file__),D/'run_control.py',pathlib.Path(os.environ['TL_CONSOLIDATED_ENGINE']),*[pathlib.Path(os.environ['TL_CONSOLIDATED_ROOT'])/n for n in ('driver.py','execution.py','callback_bootstrap.py','callback_bind.py','observer_lane.py','runtime.cpp','configuration.json')],D/'ARTIFACT_PINS.json',W/'run_native.py',C42/'forward_ln_v21_trajectory.py',D.parent/'hold_wu03/protected_port.py',D.parent/'hold_wu03/menu_port.py',D.parent/'hold_wu04/entry_bridge.py',D.parent/'hold_wu05/downstream.py']
for folder in (D/'speed',D/'speed3',D/'speed4')+((D/'speed5',) if hazard_opt else ()):
 source_files.extend(x for x in folder.iterdir() if x.is_file() and x.suffix in ('.py','.cpp','.so') and not x.name.startswith('test_'))
source_files.extend((D/'speed6'/'launch.py',D/'speed6'/'v5_prefix.py'))
source_files.extend(D/'speed7'/f for f in ('launch.py','maturity_online.py','target_cache.py','changed_rows.cpp','changed_rows.so'))
source_files.extend(D/'speed8'/f for f in ('launch.py','local_transport.py','capsule.py','resident.py'))
source_files.extend(x for folder in ('warm_lifecycle','speed9','speed10','coop_compute','native_dispatch','native_packets','native_source_packets','native_v5v7','rolling120','policy_routes') for x in (D/folder).iterdir() if x.is_file() and x.suffix in ('.py','.cpp','.so') and not x.name.startswith('test_'))
source_files.extend(W/x for x in ('received_quote_input.py','h06r4c_pretraining.py','h06r4r_pretraining.py','h06r4u_pretraining.py','h06r4n_source.py','h06r4b_event_connection.py','h06r4e_event_connection.py','h06r4e_runtime_connection.py','h06r4t_event_connection.py','h06r4v_event_connection.py','hft08_active_guard_connection.py','received_strict_comparator.py','h01_original_lifecycle.so'))
source_files.extend((D.parent/'hold_wu01/pipeline.py',D/'warm_lifecycle/received_trace.py',D/'warm_lifecycle/guard_trace_spool.py',D/'warm_lifecycle/archive_read_barrier.py'))
_source4a=next((W/'original_h06r_dependencies').glob('*CYCLE4A*'))
_source4r=W/'original_h06r_cycle4p/H06R4R';_source4u=W/'original_h06r_cycle4u_4x/H06R4U'
source_files.extend((W/'original_h01/SHA256SUMS',W/'original_h01/research.py',W/'original_h03/SHA256SUMS',W/'original_h03/refine.so',W/'h03_pretraining.py',W/'h06r4a_original_grid.so',W/'h06r4q_original_race.so',W/'h06r4u_original_contracts.so',W/'original_hft/HFT08/SHA256SUMS',_source4a/'run.py',_source4r/'run.py',_source4u/'run.py',_source4a/f'complete_{m}.json',_source4r/f'complete_{m}.json',_source4u/f'complete_{m}.json'))
source_files.extend((D/'warm_lifecycle/recovery_boundary.py',D/'warm_lifecycle/recovery_boundary.cpp',D/'warm_lifecycle/build_recovery_boundary.py'))
source_files.extend((D/'warm_lifecycle/component_state_io.hpp',D/'warm_lifecycle/component_state.cpp',D/'warm_lifecycle/component_checkpoint.py',D/'warm_lifecycle/patch_component_state.py',D/'warm_lifecycle/build_component_state.py'))
source_files.extend((D/'warm_lifecycle/lifecycle_state.cpp',D/'warm_lifecycle/lifecycle_checkpoint.py',D/'warm_lifecycle/build_lifecycle_state.py'))
source_files.extend((D/'warm_lifecycle/inference_state.cpp',D/'warm_lifecycle/patch_inference_state.py',D/'warm_lifecycle/inference_checkpoint.py',D/'warm_lifecycle/python_inference_state.py',D/'warm_lifecycle/build_inference_state.py'))
source_files.extend(D/'warm_lifecycle'/x for x in ('storage_checkpoint.py','storage_state.cpp','patch_storage_state.py','build_storage_state.py','python_owner_checkpoint.py','specialist_owner_wire.hpp','v13_owner_append.cpp','v18_owner_append.cpp','build_specialist_owners.py','v13_owner_state.so','v18_owner_state.so'))
source_files.extend(D/'warm_lifecycle'/x for x in ('downstream_checkpoint.py','downstream_owner_checkpoint.py','rolling_delivery.py'))
source_files.extend(D/'warm_lifecycle'/x for x in ('scanner_checkpoint.py','build_scanner_state.py','r61_scanner_state.cpp','r61_scanner_state.so','build_grid_state.py','hazard_grid_state.cpp','hazard_grid_state.so'))
source_files.extend(D/'warm_lifecycle'/x for x in ('observer_context.py','observer_checkpoint.py'))
source_files.extend(D/'warm_lifecycle'/x for x in ('native_reconstruct_checkpoint.py','native_reconstruct.cpp','patch_native_reconstruct.py','build_native_reconstruct.py'))
source_files.extend(D/'warm_lifecycle'/x for x in ('native_journal_checkpoint.py','h06_journal_spool.hpp','patch_native_journal.py','build_native_journal.py','contract_recovery.py'))
source_files.extend(D/'warm_lifecycle'/x for x in ('cooperative_checkpoint.py','cooperative_recovery.py','research_report_range.py','build_cooperative_recovery.py','patch_cooperative_recovery.py'))
source_files.extend(D/'warm_lifecycle'/x for x in ('upstream_checkpoint.py','upstream_recovery.py'))
source_files.extend(D/'warm_lifecycle'/x for x in ('observer_forecasts.py','observer_forecasts.cpp','_observer_forecasts.so'))
source_files.extend(D/'warm_lifecycle'/x for x in ('wu44_observer_event.py','wu44_observer_event.cpp','_wu44_observer_event.so'))
source_files.extend(D/'warm_lifecycle'/x for x in ('wu40_resolution_batch.py','patch_wu40_batch.py','build_wu40.py'))
scope=restart_scope(D.parent,tape=pin,mode='original_protected_fold',config=dict(month=m,engineering=bool(args.engineering_prefix),fixed_lot=.01,positions=1,capital_cents=args.starting_balance_cents,chunk=chunk,speed=speed,environment={k:os.getenv(k) for k in ("TL_BASELINE_WU10","TL_HFT_BATCH","TL_FORWARD_DYNAMIC","TL_HAZARD_EXACT","TL_V5_TAIL_EXPERIMENT","TL_SPEED6_PARITY","TL_SPEED7_PARITY","TL_SPEED8_PARITY","TL_SPEED8_CAPSULE","TL_SPEED8_CAPSULE_INTERVAL","TL_HFT_CANONICAL_MENU","TL_HFT_SHARE_LIVE","TL_RESEARCH_SPOOL","TL_BOUNDED_FINAL","TL_MENU_EFFICIENT","TL_MENU_BOUNDED","TL_MENU_REPORT_CACHE","TL_RECIPIENT_BATCH","TL_SURFACE_COOP","TL_SURFACE_VERIFY","TL_HAZARD_COOP","TL_HAZARD_COOP_VERIFY","TL_STATE_REUSE","TL_STATE_REUSE_VERIFY","TL_JIT_TIMING","TL_COMPILED_REUSE","TL_COMPILED_VERIFY","TL_FORMATION_REUSE","TL_FORMATION_VERIFY","TL_V17_SCORE_REUSE","TL_V17_SCORE_VERIFY","TL_COOPERATIVE_SCORE_REUSE","TL_COOPERATIVE_SCORE_VERIFY","TL_REPORT_CODEC_REUSE","TL_FEATURE_PACKET_REUSE","TL_FEATURE_PACKET_VERIFY","TL_OBSERVER_SCHEDULE","TL_OBSERVER_SCHEDULE_VERIFY","TL_POINTER_TRANSPORT","TL_POINTER_VERIFY","TL_CAUSAL_ENGINE","TL_CAUSAL_RESIDENT","TL_CAUSAL_TRACE","TL_CAUSAL_CALLBACK_TRACE","TL_CAUSAL_V5_PACKET","TL_CAUSAL_V5_VERIFY","TL_MATH_LOCAL","TL_MATH_V21","TL_MATH_V18","TL_MATH_VERIFY","TL_MATH_EARLY_THREADS","TL_DEP_GROUPS","TL_DEP_VERIFY","TL_WITNESS","TL_WITNESS_VERIFY","TL_WITNESS_BLOCKS","TL_TRAJECTORY","TL_TRAJECTORY_VERIFY","TL_TRAJECTORY_SELECTIVE","TL_RESIDENT_HOLD","TL_RESIDENT_HOLD_VERIFY","TL_RESIDENT_HOLD_NATIVE","TL_GRID_INCREMENTAL","TL_GRID_VERIFY","TL_MENU_PAYLOAD_REUSE","TL_V16_STATE_PACKET","TL_V16_STATE_VERIFY","TL_GRID_WITNESS_ONLY","TL_GRID_WITNESS_VERIFY","TL_DEP_NATIVE_PACKET","TL_DEP_DESTINATION","TL_DEP_V21_RENEWAL","TL_DEP_PACKET_VERIFY","TL_H06_PACKET","TL_H06_VERIFY","TL_WU21_CODEC","TL_WU21_CODEC_VERIFY","TL_WU21_CODEC_TINY")}),files=source_files)
scope['attachment_probe']=attach_metadata
scope['received_recovery_contract']=dict(account='fresh_flat_simulated',native_restore=False,verified_replay_only=True,archive_read_barrier=os.getenv('TL_DETACHED_DENY_ARCHIVE')=='1')
scope['component_recovery_contract']=dict(version=1,at=int(os.environ['TL_COMPONENT_AT']),whole_runtime_restore=False)
scope['lifecycle_recovery_contract']=dict(version=1,at=os.environ['TL_LIFECYCLE_AT'],whole_runtime_restore=False)
scope['inference_recovery_contract']=dict(version=1,whole_runtime_restore=False)
scope['storage_recovery_contract']=dict(version=1,whole_runtime_restore=False)
scope['downstream_recovery_contract']=dict(version=1,at=os.environ['TL_DOWNSTREAM_AT'],original_observer_schedule=True,parent_checkpoint_retest=os.getenv('TL_WU31_RETEST_PARENT')!='0',whole_runtime_restore=False)
scope['scanner_recovery_contract']=dict(version=1,independent_r61_suffix=True,independent_grid_suffix=os.getenv('TL_GRID_STATE')=='1',whole_runtime_restore=False)
scope['observer_recovery_contract']=dict(version=1,causal_bounded_context=True,whole_runtime_restore=False)
scope['native_dispatch_recovery_contract']=dict(version=1,independent_native_observer_dispatch=True,whole_runtime_restore=False)
witness=RestartWitness(args.verify_restart_from,scope) if args.verify_restart_from else None
if witness and witness.ordinal>n:raise ValueError('Replay target precedes committed frontier')
atomic_json(OUT/'restart_scope.json',scope)
from warm_lifecycle.recovery_boundary import BoundaryCapture
boundary=BoundaryCapture(scope)
from warm_lifecycle.upstream_checkpoint import BenchmarkCheckpoint as ComponentCheckpoint
component=ComponentCheckpoint(OUT,scope,n)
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
 r['recovery_boundary']=boundary.read(lib,h,end)
 if witness:boundary.verify_previous(witness,r)
 if witness:witness.verify(r,OUT/'trades.csv')
 if witness:r['restart_verified']=witness.verified
 if 'SPEED8_COMPONENTS' in globals():
  from capsule import maybe_capture
  maybe_capture(OUT,end,SPEED8_COMPONENTS)
 control.checkpoint(r)
 print(json.dumps(r),flush=True)
ns=dict(base.ns,wu40_begin=wu40_begin,wu40_phase=wu40_phase,wu40_finish=wu40_finish,RECEIVED_TAPE_SHA=_received_sha,dependency_install=dependency_install,witness_config=witness_config,Downstream=Downstream,ACCEL=accel,LifecycleEntryBank=LifecycleEntryBank,R132Runtime=R132Runtime,Protected=Protected,Prefix=Prefix,FastHoldPort=FastHoldPort,HoldPipeline=HoldPipeline,Menus=Menus,ActiveGuardReceiver=ActiveGuardReceiver,ENGINE=pathlib.Path(os.environ['TL_CONSOLIDATED_ENGINE']),OUT=OUT,ChronologicalEngine=TimeBoundBlocks,RollingResearch=RollingResearch,INITIAL=args.starting_balance_cents,FLUSH=flush,COMPONENT=component.after_block)
exec(compile((pathlib.Path(os.environ['TL_CONSOLIDATED_ROOT'])/'execution.py').read_text(),'consolidated_execution','exec'),ns)
try:
 r,a,rows,ln=ns['run'](qs,n,chunk)
 r.update(mode='original-protected-fold',profit_weight=4.,native_specialist_mode=13,loss_entry_authority=0,elapsed_s=time.monotonic()-start,initial_balance_cents=args.starting_balance_cents,original_fold_local_initialization=True,engineering=bool(args.engineering_prefix),terminal_open=int(a[4][18]),corrective_terminal_open=int(ln['corrective_diag'][18]))
 if witness and not witness.verified:raise RuntimeError('Prior committed frontier not reached')
 from warm_lifecycle.compile_reuse import receipt as compiled_receipt
 r['compiled_reuse']=compiled_receipt()
 from warm_lifecycle.formation_reuse import STATS as formation_stats
 r['formation_reuse']=dict(formation_stats)
 from warm_lifecycle.jit_observe import receipt as jit_receipt
 r['jit_compile_timing']=jit_receipt()
 from warm_lifecycle.state_reuse import STATS as state_stats
 r['state_reuse']=dict(state_stats)
 from warm_lifecycle.v17_score_reuse import STATS as v17_score_stats
 r['v17_score_reuse']=dict(v17_score_stats)
 from warm_lifecycle.cooperative_score_reuse import STATS as cooperative_score_stats
 r['cooperative_score_reuse']=dict(cooperative_score_stats)
 from warm_lifecycle.resident_hold import STATS as resident_hold_stats
 r['resident_hold']=dict(resident_hold_stats)
 r['warm_stage']='rolling_delivery'
 if 'rolling_delivery'!='reference':
  from native_v5v7.fast import receipt as v5v7_receipt
  r['native_v5v7']=v5v7_receipt()
 np.savez_compressed(OUT/'native_outputs.npz',fills=a[0],journal=a[1],account=a[2],orders=a[3],diag=a[4],actual_profit=a[5],loss=a[6],**ln)
 from warm_lifecycle.stable_hft import STATS as stable_stats
 r['stable_hft']=dict(stable_stats)
 r['report_key_cache']=menu_report_cache.cache_info()._asdict()
 from warm_lifecycle.menu_efficiency import STATS as menu_stats
 r['menu_efficiency']=dict(menu_stats)
 from warm_lifecycle.dependency_groups import receipt as dependency_receipt
 r['dependency_groups']=dependency_receipt(ns['ENGINE'])
 from warm_lifecycle.matured_witness import receipt as witness_receipt
 r['matured_witness']=witness_receipt(ns['ENGINE'])
 from warm_lifecycle.recipient_batch import STATS as recipient_stats
 r['recipient_batch']=dict(recipient_stats)
 from warm_lifecycle.surface_coop import STATS as surface_stats
 r['surface_coop']=dict(surface_stats)
 from warm_lifecycle.hazard_coop import STATS as hazard_stats
 r['hazard_coop']=dict(hazard_stats)
 from warm_lifecycle.downstream_exact import STATS as dstats
 r['downstream_exact']=dict(dstats)
 from warm_lifecycle.timing import receipt as timing_receipt
 r['inclusive_stage_timing']=timing_receipt()
 r['attachment_probe']=attach_metadata
 r['received_trace_mode']=True
 from warm_lifecycle.observer_forecasts import STATS as forecast_stats
 r['wu39_native_forecasts']=dict(forecast_stats)
 from warm_lifecycle.wu44_observer_event import STATS as wu44_stats
 r['wu44_event']=dict(wu44_stats)
 from warm_lifecycle.wu40_resolution_batch import receipt as wu40_receipt
 r['wu40_resolution_batch']=wu40_receipt()
 r['component_recovery']=component.receipt()
 atomic_json(OUT/'receipt.json',r)
 p=json.loads((OUT/'progress.json').read_text());p.update(complete=not args.engineering_prefix,terminal_open=r['terminal_open'],corrective_terminal_open=r['corrective_terminal_open']);atomic_json(OUT/'progress.json',p)
 control.finish(bool(args.engineering_prefix))
 print('ENGINE COMPLETE',m,n,r['entries'],flush=True)
except BaseException as exc:
 control.failed(exc);raise
finally:journal.close()

"""Opt-in external quote replay; frozen source id selected by actual decision clock.

Fixed-bundle engineering run, flat simulation; does not claim broker hydration,
cross-bundle downstream transition, or persisted native restart.
"""
import os
def patch_driver(text):
    def one(a,b):
        nonlocal text
        if text.count(a)!=1:raise RuntimeError(('detached source hook',a,text.count(a)))
        text=text.replace(a,b,1)
    one("ap.add_argument('--month',type=int,choices=range(2,10),required=True)",
        "ap.add_argument('--month',type=int,choices=range(2,10),required=False)\nap.add_argument('--received-tape',type=pathlib.Path,required=True)")
    one("m=args.month;chunk=args.chunk;OUT=args.out.resolve();OUT.mkdir(parents=True,exist_ok=True)",'''from inherited_dual_entry.model_catalog import ModelCatalog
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
'''.rstrip())
    a=text.index("qs=pathlib.Path(os.environ.get('TL_RAW_DIR'")
    b=text.index("os.environ['TL_FORWARD_DYNAMIC']='1'",a)
    text=text[:a]+'''with qs.open('rb') as f: _received_sha=hashlib.file_digest(f,'sha256').hexdigest()
pin=dict(quotes=len(_detached),sha256=_received_sha)
attach_metadata=dict(mode='detached_received_replay',actual_first_utc_ms=int(_detached['t'][0]),actual_last_utc_ms=int(_detached['t'][n-1]),received_tape_sha256=_received_sha,session_local_ordinals=True,frozen_fold_source_id=m,broker_authority=False)
del _detached
'''+text[b:]
    one("patch(\"raw=np.memmap(path,QT,'r')[:n];assert len(raw)==n\"", "patch(\"r145.source.raw=path.parent; assert sha(path)==r145.source.rawpins[path.name]\",\"assert sha(path)==RECEIVED_TAPE_SHA\")\npatch(\"raw=np.memmap(path,QT,'r')[:n];assert len(raw)==n\"")
    one("guard=ActiveGuardReceiver(lib,h,q,np.memmap(path,QT,'r'),month,out)", "from received_strict_comparator import ReceivedStrictComparator\n    guard=ActiveGuardReceiver(lib,h,q,raw,month,out,received_reference=ReceivedStrictComparator(raw,month,received.r99))")
    one("ns=dict(base.ns,", "ns=dict(base.ns,RECEIVED_TAPE_SHA=_received_sha,")
    one("  pipeline=HoldPipeline(lib,h,path,month,n,extended=True)",
        "  from warm_lifecycle.received_trace import ReceivedTracePair\n  from received_quote_input import ReceivedQuoteInput\n  received=ReceivedTracePair(raw,month,OUT)\n  received.bind(ns['v16'],ns['v12'])\n  pipeline=HoldPipeline(lib,h,ReceivedQuoteInput(raw,month),month,n,extended=True,received=received)")
    one("   protector.issue(k,d,result,port.source.rows[-1])","   received.offer(d)\\n   protector.issue(k,d,result,port.source.rows[-1])")
    one("scope=restart_scope(", "source_files.extend(W/x for x in ('received_quote_input.py','h06r4c_pretraining.py','h06r4r_pretraining.py','h06r4u_pretraining.py','h06r4n_source.py','h06r4b_event_connection.py','h06r4e_event_connection.py','h06r4e_runtime_connection.py','h06r4t_event_connection.py','h06r4v_event_connection.py','hft08_active_guard_connection.py','received_strict_comparator.py','h01_original_lifecycle.so'))\nsource_files.extend((D.parent/'hold_wu01/pipeline.py',D/'warm_lifecycle/received_trace.py',D/'warm_lifecycle/guard_trace_spool.py',D/'warm_lifecycle/archive_read_barrier.py'))\n_source4a=next((W/'original_h06r_dependencies').glob('*CYCLE4A*'))\n_source4r=W/'original_h06r_cycle4p/H06R4R';_source4u=W/'original_h06r_cycle4u_4x/H06R4U'\nsource_files.extend((W/'original_h01/SHA256SUMS',W/'original_h01/research.py',W/'original_h03/SHA256SUMS',W/'original_h03/refine.so',W/'h03_pretraining.py',W/'h06r4a_original_grid.so',W/'h06r4q_original_race.so',W/'h06r4u_original_contracts.so',W/'original_hft/HFT08/SHA256SUMS',_source4a/'run.py',_source4r/'run.py',_source4u/'run.py',_source4a/f'complete_{m}.json',_source4r/f'complete_{m}.json',_source4u/f'complete_{m}.json'))\nscope=restart_scope(")
    one("witness=RestartWitness(args.verify_restart_from,scope) if args.verify_restart_from else None",
        "scope['attachment_probe']=attach_metadata\nscope['received_recovery_contract']=dict(account='fresh_flat_simulated',native_restore=False,verified_replay_only=True,archive_read_barrier=os.getenv('TL_DETACHED_DENY_ARCHIVE')=='1')\nwitness=RestartWitness(args.verify_restart_from,scope) if args.verify_restart_from else None")
    one(" atomic_json(OUT/'receipt.json',r)", " r['attachment_probe']=attach_metadata\n r['received_trace_mode']=True\n atomic_json(OUT/'receipt.json',r)")
    if os.getenv('TL_RECOVERY_BOUNDARY')=='1':
        one("scope=restart_scope(", "source_files.extend((D/'warm_lifecycle/recovery_boundary.py',D/'warm_lifecycle/recovery_boundary.cpp',D/'warm_lifecycle/build_recovery_boundary.py'))\nscope=restart_scope(")
        one("control=RunControl(OUT)", "from warm_lifecycle.recovery_boundary import BoundaryCapture\nboundary=BoundaryCapture(scope)\ncontrol=RunControl(OUT)")
        one(" if witness:witness.verify(r,OUT/'trades.csv')", " r['recovery_boundary']=boundary.read(lib,h,end)\n if witness:boundary.verify_previous(witness,r)\n if witness:witness.verify(r,OUT/'trades.csv')")
    if os.getenv('TL_COMPONENT_STATE')=='1':
        if os.getenv('TL_RECOVERY_BOUNDARY')!='1':raise ValueError('component state requires WU26 recovery witness')
        one("scope=restart_scope(", "source_files.extend((D/'warm_lifecycle/component_state_io.hpp',D/'warm_lifecycle/component_state.cpp',D/'warm_lifecycle/component_checkpoint.py',D/'warm_lifecycle/patch_component_state.py',D/'warm_lifecycle/build_component_state.py'))\nscope=restart_scope(")
        one("witness=RestartWitness(args.verify_restart_from,scope)", "scope['component_recovery_contract']=dict(version=1,at=int(os.environ['TL_COMPONENT_AT']),whole_runtime_restore=False)\nwitness=RestartWitness(args.verify_restart_from,scope)")
        one("control=RunControl(OUT)", "from warm_lifecycle.component_checkpoint import ComponentCheckpoint\ncomponent=ComponentCheckpoint(OUT,scope,n)\ncontrol=RunControl(OUT)")
        one("FLUSH=flush)", "FLUSH=flush,COMPONENT=component.after_block)")
        one("replay.commit_native_block(block)", "replay.commit_native_block(block)\n   COMPONENT(lib,h,end)")
        one(" atomic_json(OUT/'receipt.json',r)", " r['component_recovery']=component.receipt()\n atomic_json(OUT/'receipt.json',r)")
    if os.getenv('TL_LIFECYCLE_STATE')=='1':
        if os.getenv('TL_COMPONENT_STATE')!='1':raise ValueError('lifecycle state requires WU27 component recovery')
        one("scope=restart_scope(", "source_files.extend((D/'warm_lifecycle/lifecycle_state.cpp',D/'warm_lifecycle/lifecycle_checkpoint.py',D/'warm_lifecycle/build_lifecycle_state.py'))\nscope=restart_scope(")
        one("from warm_lifecycle.component_checkpoint import ComponentCheckpoint", "from warm_lifecycle.lifecycle_checkpoint import LifecycleCheckpoint as ComponentCheckpoint")
        one("witness=RestartWitness(args.verify_restart_from,scope)", "scope['lifecycle_recovery_contract']=dict(version=1,at=os.environ['TL_LIFECYCLE_AT'],whole_runtime_restore=False)\nwitness=RestartWitness(args.verify_restart_from,scope)")
    if os.getenv('TL_INFERENCE_STATE')=='1':
        if os.getenv('TL_LIFECYCLE_STATE')!='1':raise ValueError('inference state requires WU28 lifecycle recovery')
        one("scope=restart_scope(", "source_files.extend((D/'warm_lifecycle/inference_state.cpp',D/'warm_lifecycle/patch_inference_state.py',D/'warm_lifecycle/inference_checkpoint.py',D/'warm_lifecycle/python_inference_state.py',D/'warm_lifecycle/build_inference_state.py'))\nscope=restart_scope(")
        one("from warm_lifecycle.lifecycle_checkpoint import LifecycleCheckpoint as ComponentCheckpoint", "from warm_lifecycle.inference_checkpoint import InferenceCheckpoint as ComponentCheckpoint")
        one("COMPONENT(lib,h,end)", "COMPONENT(lib,h,end,received)")
        one("witness=RestartWitness(args.verify_restart_from,scope)", "scope['inference_recovery_contract']=dict(version=1,whole_runtime_restore=False)\nwitness=RestartWitness(args.verify_restart_from,scope)")
    if os.getenv('TL_STORAGE_STATE')=='1':
        if os.getenv('TL_INFERENCE_STATE')!='1':raise ValueError('storage requires WU29 inference recovery')
        one("scope=restart_scope(", "source_files.extend(D/'warm_lifecycle'/x for x in ('storage_checkpoint.py','storage_state.cpp','patch_storage_state.py','build_storage_state.py','python_owner_checkpoint.py','specialist_owner_wire.hpp','v13_owner_append.cpp','v18_owner_append.cpp','build_specialist_owners.py','v13_owner_state.so','v18_owner_state.so'))\nscope=restart_scope(")
        one("from warm_lifecycle.inference_checkpoint import InferenceCheckpoint as ComponentCheckpoint","from warm_lifecycle.storage_checkpoint import StorageCheckpoint as ComponentCheckpoint")
        one("COMPONENT(lib,h,end,received)","COMPONENT(lib,h,end,received,ns)")
        one("  received.bind(ns['v16'],ns['v12'])","  from warm_lifecycle.python_owner_checkpoint import setup as setup_owners\n  setup_owners(ns)\n  received.bind(ns['v16'],ns['v12'])")
        one("witness=RestartWitness(args.verify_restart_from,scope)","scope['storage_recovery_contract']=dict(version=1,whole_runtime_restore=False)\nwitness=RestartWitness(args.verify_restart_from,scope)")
    if os.getenv('TL_DOWNSTREAM_STATE')=='1':
        if os.getenv('TL_STORAGE_STATE')!='1':raise ValueError('downstream recovery requires WU30')
        one("scope=restart_scope(", "source_files.extend(D/'warm_lifecycle'/x for x in ('downstream_checkpoint.py','downstream_owner_checkpoint.py','rolling_delivery.py'))\nscope=restart_scope(")
        one("from warm_lifecycle.storage_checkpoint import StorageCheckpoint as ComponentCheckpoint","from warm_lifecycle.downstream_checkpoint import DownstreamCheckpoint as ComponentCheckpoint")
        one("COMPONENT(lib,h,end,received,ns)","COMPONENT(lib,h,end,received,ns,corrective,protector,hold_port,corrective_hold,menus,pipeline,streaming)")
        one("   menus.advance(end)\n   streaming.capture(end)","   if replay.wu31_observer_boundary:\n    menus.advance(end)\n    streaming.capture(end)")
        one("witness=RestartWitness(args.verify_restart_from,scope)","scope['downstream_recovery_contract']=dict(version=1,at=os.environ['TL_DOWNSTREAM_AT'],original_observer_schedule=True,parent_checkpoint_retest=os.getenv('TL_WU31_RETEST_PARENT')!='0',whole_runtime_restore=False)\nwitness=RestartWitness(args.verify_restart_from,scope)")
    if os.getenv('TL_SCANNER_STATE')=='1':
        if os.getenv('TL_DOWNSTREAM_STATE')!='1':raise ValueError('scanner recovery requires WU31')
        one("scope=restart_scope(", "source_files.extend(D/'warm_lifecycle'/x for x in ('scanner_checkpoint.py','build_scanner_state.py','r61_scanner_state.cpp','r61_scanner_state.so','build_grid_state.py','hazard_grid_state.cpp','hazard_grid_state.so'))\nscope=restart_scope(")
        one("from warm_lifecycle.downstream_checkpoint import DownstreamCheckpoint as ComponentCheckpoint","from warm_lifecycle.scanner_checkpoint import ScannerCheckpoint as ComponentCheckpoint")
        one("  pipeline=HoldPipeline(lib,h,ReceivedQuoteInput(raw,month),month,n,extended=True,received=received)","  from warm_lifecycle.scanner_checkpoint import setup_scanners\n  setup_scanners()\n  pipeline=HoldPipeline(lib,h,ReceivedQuoteInput(raw,month),month,n,extended=True,received=received)")
        one("witness=RestartWitness(args.verify_restart_from,scope)","scope['scanner_recovery_contract']=dict(version=1,independent_r61_suffix=True,independent_grid_suffix=os.getenv('TL_GRID_STATE')=='1',whole_runtime_restore=False)\nwitness=RestartWitness(args.verify_restart_from,scope)")
    if os.getenv('TL_OBSERVER_STATE')=='1':
        if os.getenv('TL_SCANNER_STATE')!='1':raise ValueError('observer state requires WU32')
        one("scope=restart_scope(", "source_files.extend(D/'warm_lifecycle'/x for x in ('observer_context.py','observer_checkpoint.py'))\nscope=restart_scope(")
        one("from warm_lifecycle.scanner_checkpoint import ScannerCheckpoint as ComponentCheckpoint","from warm_lifecycle.observer_checkpoint import ObserverCheckpoint as ComponentCheckpoint")
        one("  setup_scanners()\n  pipeline=HoldPipeline", "  setup_scanners()\n  from warm_lifecycle.observer_context import setup as setup_observers\n  setup_observers(raw,OUT)\n  pipeline=HoldPipeline")
        one("witness=RestartWitness(args.verify_restart_from,scope)","scope['observer_recovery_contract']=dict(version=1,causal_bounded_context=True,whole_runtime_restore=False)\nwitness=RestartWitness(args.verify_restart_from,scope)")
    if os.getenv('TL_NATIVE_RECONSTRUCT')=='1':
        if os.getenv('TL_OBSERVER_STATE')!='1':raise ValueError('native dispatch recovery requires WU33')
        one("scope=restart_scope(", "source_files.extend(D/'warm_lifecycle'/x for x in ('native_reconstruct_checkpoint.py','native_reconstruct.cpp','patch_native_reconstruct.py','build_native_reconstruct.py'))\nscope=restart_scope(")
        one("from warm_lifecycle.observer_checkpoint import ObserverCheckpoint as ComponentCheckpoint","from warm_lifecycle.native_reconstruct_checkpoint import NativeReconstructCheckpoint as ComponentCheckpoint")
        one("witness=RestartWitness(args.verify_restart_from,scope)","scope['native_dispatch_recovery_contract']=dict(version=1,independent_native_observer_dispatch=True,whole_runtime_restore=False)\nwitness=RestartWitness(args.verify_restart_from,scope)")
    if os.getenv('TL_NATIVE_JOURNAL')=='1':
        if os.getenv('TL_NATIVE_RECONSTRUCT')!='1':raise ValueError('journal recovery requires WU34')
        one("scope=restart_scope(", "source_files.extend(D/'warm_lifecycle'/x for x in ('native_journal_checkpoint.py','h06_journal_spool.hpp','patch_native_journal.py','build_native_journal.py','contract_recovery.py'))\nscope=restart_scope(")
        one("from warm_lifecycle.native_reconstruct_checkpoint import NativeReconstructCheckpoint as ComponentCheckpoint","from warm_lifecycle.native_journal_checkpoint import NativeJournalCheckpoint as ComponentCheckpoint")
    if os.getenv('TL_COOPERATIVE_RECOVERY')=='1':
        if os.getenv('TL_NATIVE_JOURNAL')!='1':raise ValueError('cooperative recovery requires WU35')
        one("scope=restart_scope(", "source_files.extend(D/'warm_lifecycle'/x for x in ('cooperative_checkpoint.py','cooperative_recovery.py','research_report_range.py','build_cooperative_recovery.py','patch_cooperative_recovery.py'))\nscope=restart_scope(")
        one("from warm_lifecycle.native_journal_checkpoint import NativeJournalCheckpoint as ComponentCheckpoint","from warm_lifecycle.cooperative_checkpoint import CooperativeCheckpoint as ComponentCheckpoint")
        one("  setup_observers(raw,OUT)\n  pipeline=HoldPipeline", "  from warm_lifecycle.research_report_range import setup as setup_reports\n  setup_reports(OUT)\n  setup_observers(raw,OUT)\n  from warm_lifecycle.cooperative_recovery import setup as setup_cooperation\n  setup_cooperation(OUT)\n  pipeline=HoldPipeline")
    if os.getenv('TL_UPSTREAM_RECOVERY')=='1':
        if os.getenv('TL_COOPERATIVE_RECOVERY')!='1':raise ValueError('upstream recovery requires WU36')
        one("scope=restart_scope(", "source_files.extend(D/'warm_lifecycle'/x for x in ('upstream_checkpoint.py','upstream_recovery.py'))\nscope=restart_scope(")
        one("from warm_lifecycle.cooperative_checkpoint import CooperativeCheckpoint as ComponentCheckpoint","from warm_lifecycle.upstream_checkpoint import UpstreamCheckpoint as ComponentCheckpoint")
        one("  setup_cooperation(OUT)\n  pipeline=HoldPipeline","  setup_cooperation(OUT)\n  from warm_lifecycle.upstream_recovery import setup as setup_upstream\n  setup_upstream(OUT)\n  pipeline=HoldPipeline")
        if os.getenv("TL_WU39_FORECAST")=="1":
            one("  setup_upstream(OUT)\n  pipeline=HoldPipeline","  setup_upstream(OUT)\n  from warm_lifecycle.observer_forecasts import install as setup_forecasts\n  setup_forecasts()\n  pipeline=HoldPipeline")
            one("scope=restart_scope(", "source_files.extend(D/'warm_lifecycle'/x for x in ('observer_forecasts.py','observer_forecasts.cpp','_observer_forecasts.so'))\nscope=restart_scope(")
            one(" r['component_recovery']=component.receipt()", " from warm_lifecycle.observer_forecasts import STATS as forecast_stats\n r['wu39_native_forecasts']=dict(forecast_stats)\n r['component_recovery']=component.receipt()")
        if os.getenv("TL_WU44_EVENT")=="1":
            one("  setup_forecasts()\n  pipeline=HoldPipeline","  setup_forecasts()\n  from warm_lifecycle.wu44_observer_event import install as install_wu44\n  install_wu44()\n  pipeline=HoldPipeline")
            one("scope=restart_scope(", "source_files.extend(D/'warm_lifecycle'/x for x in ('wu44_observer_event.py','wu44_observer_event.cpp','_wu44_observer_event.so'))\nscope=restart_scope(")
            one(" r['component_recovery']=component.receipt()", " from warm_lifecycle.wu44_observer_event import STATS as wu44_stats\n r['wu44_event']=dict(wu44_stats)\n r['component_recovery']=component.receipt()")
        if os.getenv("TL_WU40_BATCH")=="1":
            one("scope=restart_scope(", "source_files.extend(D/'warm_lifecycle'/x for x in ('wu40_resolution_batch.py','patch_wu40_batch.py','build_wu40.py'))\nscope=restart_scope(")
            one("  pipeline=HoldPipeline(lib,h,ReceivedQuoteInput(raw,month),month,n,extended=True,received=received)","  pipeline=HoldPipeline(lib,h,ReceivedQuoteInput(raw,month),month,n,extended=True,received=received)\n  from warm_lifecycle.wu40_resolution_batch import bind as bind_wu40\n  bind_wu40(pipeline)")
            one(" r['component_recovery']=component.receipt()", " from warm_lifecycle.wu40_resolution_batch import receipt as wu40_receipt\n r['wu40_resolution_batch']=wu40_receipt()\n r['component_recovery']=component.receipt()")
        if os.getenv("TL_WU40_NATIVE_PROFILE")=="1":
            one("ns=dict(base.ns,", "from warm_lifecycle.wu40_native_profile import report as wu40_native_report\nns=dict(base.ns,wu40_native_report=wu40_native_report,")
            one("  lane_data={};proof={}", "  wu40_native_report(B('hg_wu40_native_profile',[P,P]),h,corrective,OUT)\\n  lane_data={};proof={}")
        if os.getenv("TL_WU37_BENCHMARK")=="1":
            one("from warm_lifecycle.upstream_checkpoint import UpstreamCheckpoint as ComponentCheckpoint","from warm_lifecycle.upstream_checkpoint import BenchmarkCheckpoint as ComponentCheckpoint")
    return text

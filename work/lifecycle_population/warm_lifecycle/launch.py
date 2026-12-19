"""Warm-month engineering harness; parent retained unchanged.
Use frozen fold assets and the original paired downstream callbacks.
"""
from pathlib import Path
import os,sys
# Set the inherited runner's intended thread contract BEFORE any numerical
# library import by JIT/compile hooks. Preserve the original control mode.
early_threads=os.getenv('TL_MATH_EARLY_THREADS','0')
if early_threads!='0':
 if early_threads not in ('1','2','4','8'):raise ValueError('unsupported early BLAS test')
 for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]=early_threads
 for key in ('OMP_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[key]='1'
D=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(D))
if os.getenv('TL_DETACHED_DENY_ARCHIVE')=='1':
 if os.getenv('TL_DETACHED_RECEIVED')!='1':raise ValueError('archive barrier only for detached received candidate')
 from warm_lifecycle.archive_read_barrier import install
 install()
from speed8.launch import source_patch as speed8_patch
p=D/'run_coinexx_protected_month.py'
stage=os.getenv('TL_WARM_STAGE','reference')
s=speed8_patch('protected_month',p.read_bytes())
def one(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError((a,s.count(a)))
 s=s.replace(a,b,1)
# This historical runner's persist keyword was not in the restored Menus ABI.
# Keep original full diagnostic capture for the bounded engineering replay.
one("OUT/f'm{month:02}_{n}_menus',persist=False","OUT/f'm{month:02}_{n}_menus'")
# Capture connected hold/protection path receipts and independent downstream
# research receivers using exactly the original WU05 finish protocol.
old="s=s[:a]+\"  lane_data={};proof={}\\n\"+s[b:]"
snippet=(D.parent/'hold_wu05/run.py').read_text()
start=snippet.index("s=s[:a]+'''");end=snippet.index("'''+s[b:]",start)+len("'''+s[b:]")
one(old,snippet[start:end])
# Dynamic receipt arrays must be sized for the final issued frontier before
# passing them to the WU05 recipient readers.
one("  lane_data={};proof={}\n  if hold_port", "  lane_data={};proof={}\n  if dynamic:out = np.zeros((capacity*2,17),'i8')\n  assert B('hg_event_read',[P,P,P,P])(h,ptr(st),ptr(out),ptr(diag))\n  if hold_port")
# Speed9/10/etc feature and dispatch installs are separately selectable.
if stage not in ('reference','approved','shared','profile','exact','rolling','rolling_exact','rolling_profile','rolling_plerci','rolling_delivery'):raise ValueError(stage)
if stage in ('approved','shared','profile','exact','rolling','rolling_exact','rolling_profile','rolling_plerci','rolling_delivery'):
 one(' exact_speed()', ''' exact_speed()
 sys.path.insert(0,str(D/'speed9'))
 from geometry_exact import install as install_geometry
 SPEED9_GEOMETRY=install_geometry()
 sys.path.insert(0,str(D/'speed10'))
 from factor_exact import install as factor_install
 from dispatch_frozen import install as dispatch_install
 SPEED10_FACTOR=factor_install()
 SPEED10_DISPATCH=dispatch_install()''')
 one('  SPEED8_COMPONENTS=(ga,la,compact)', '''  SPEED8_COMPONENTS=(ga,la,compact)
  from stage_exact import install as install_stages
  install_stages(ns)
  from feature_exact import install as install_features
  install_features(ns)
  from coop_compute.fast import install as install_coop
  install_coop(ns)
  from native_dispatch.fast import install as install_dispatch
  install_dispatch(ns)
  from native_packets.fast import install as install_packets
  install_packets(ns)
  from native_source_packets.fast import install as install_sources
  install_sources(ns)
  from native_v5v7.fast import install as install_v5v7
  install_v5v7(ns)''')
if os.getenv('TL_COMPILED_REUSE')=='1':
 from warm_lifecycle.compile_reuse import prepare as prepare_compile_reuse
 prepare_compile_reuse()
 one('from r62_state import install as r62', 'from r62_state import install as r62\nfrom warm_lifecycle.compile_reuse import install as install_compiled_reuse\ninstall_compiled_reuse(os.getenv("TL_COMPILED_VERIFY")=="1")')
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.compile_reuse import receipt as compiled_receipt\n r['compiled_reuse']=compiled_receipt()\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_FORMATION_REUSE')=='1':
 if stage!='rolling_delivery':raise ValueError('formation reuse requires rolling_delivery')
 one('  install_coop(ns)', '  install_coop(ns)\n  from warm_lifecycle.formation_reuse import install as install_formation_reuse\n  install_formation_reuse(ns)')
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.formation_reuse import STATS as formation_stats\n r['formation_reuse']=dict(formation_stats)\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_JIT_TIMING')=='1':
 from warm_lifecycle.jit_observe import install as install_jit_timing
 install_jit_timing()
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.jit_observe import receipt as jit_receipt\n r['jit_compile_timing']=jit_receipt()\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_STATE_REUSE')=='1':
 if stage!='rolling_delivery':raise ValueError('state reuse qualified only on rolling_delivery')
 one('from downstream import Downstream',"from downstream import Downstream\nfrom warm_lifecycle.state_reuse import install_hazard_prediction\ninstall_hazard_prediction(os.getenv('TL_STATE_REUSE_VERIFY')=='1')")
 one('  install_coop(ns)', '  install_coop(ns)\n  from warm_lifecycle.state_reuse import install as install_state_reuse\n  install_state_reuse(ns)')
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.state_reuse import STATS as state_stats\n r['state_reuse']=dict(state_stats)\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_V17_SCORE_REUSE')=='1':
 if stage!='rolling_delivery' or os.getenv('TL_STATE_REUSE')!='1':raise ValueError('V17 score packet requires qualified state reuse')
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.v17_score_reuse import STATS as v17_score_stats\n r['v17_score_reuse']=dict(v17_score_stats)\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_COOPERATIVE_SCORE_REUSE')=='1':
 if stage!='rolling_delivery' or os.getenv('TL_STATE_REUSE')!='1':raise ValueError('cooperative scoring requires qualified rolling state reuse')
 one('  install_coop(ns)', '  install_coop(ns)\n  from warm_lifecycle.cooperative_score_reuse import install_regime\n  install_regime(ns["v17"])')
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.cooperative_score_reuse import STATS as cooperative_score_stats\n r['cooperative_score_reuse']=dict(cooperative_score_stats)\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_FEATURE_PACKET_REUSE')=='1':
 if stage!='rolling_delivery' or os.getenv('TL_COOPERATIVE_SCORE_REUSE')!='1':raise ValueError('feature packet requires WU08 protected scoring')
 one('  install_coop(ns)', '  install_coop(ns)\n  from warm_lifecycle.feature_packet_reuse import install as install_feature_packet\n  install_feature_packet(ns)')
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.feature_packet_reuse import STATS as feature_packet_stats\n r['feature_packet_reuse']=dict(feature_packet_stats)\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_V16_STATE_PACKET')=='1':
 if stage!='rolling_delivery' or os.getenv('TL_RESIDENT_HOLD_NATIVE')!='1' or os.getenv('TL_FEATURE_PACKET_REUSE')=='1':raise ValueError('V16 state packet requires isolated protected WU16')
 one('  install_coop(ns)', '  install_coop(ns)\n  from warm_lifecycle.v16_state_packet import install as install_v16_state_packet\n  install_v16_state_packet(ns,os.getenv("TL_V16_STATE_VERIFY")=="1")')
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.v16_state_packet import STATS as v16_packet_stats\n r['v16_state_packet']=dict(v16_packet_stats)\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_GRID_WITNESS_ONLY')=='1':
 if stage!='rolling_delivery' or os.getenv('TL_RESIDENT_HOLD_NATIVE')!='1' or os.getenv('TL_GRID_INCREMENTAL')=='1':raise ValueError('witness-only requires isolated protected WU16')
 one('from downstream import Downstream','from downstream import Downstream\nfrom warm_lifecycle.bounded_grid_witness import install as install_grid_witness\ninstall_grid_witness(os.getenv("TL_GRID_WITNESS_VERIFY")=="1")')
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.bounded_grid_witness import receipt as bounded_grid_receipt\n r['bounded_grid_witness']=bounded_grid_receipt()\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_GRID_INCREMENTAL')=='1':
 if stage!='rolling_delivery' or os.getenv('TL_RESIDENT_HOLD_NATIVE')!='1':raise ValueError('incremental grid requires protected WU16')
 one('from downstream import Downstream','from downstream import Downstream\nfrom warm_lifecycle.incremental_grid import install as install_incremental_grid\ninstall_incremental_grid(os.getenv("TL_GRID_VERIFY")=="1")')
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.incremental_grid import receipt as incremental_grid_receipt\n r['incremental_grid']=incremental_grid_receipt()\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_RESIDENT_HOLD')=='1':
 if stage!='rolling_delivery' or os.getenv('TL_WITNESS')!='1':raise ValueError('resident hold requires protected WU14')
 one('from downstream import Downstream','from downstream import Downstream\nfrom warm_lifecycle.resident_hold import install as install_resident_hold\ninstall_resident_hold(os.getenv("TL_RESIDENT_HOLD_VERIFY")=="1")')
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.resident_hold import STATS as resident_hold_stats\n r['resident_hold']=dict(resident_hold_stats)\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_REPORT_CODEC_REUSE')=='1':
 if stage!='rolling_delivery' or os.getenv('TL_RESEARCH_SPOOL')!='1':raise ValueError('report codec requires disk-backed rolling delivery')
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.report_codec import STATS as codec_stats\n r['report_codec_reuse']=dict(codec_stats)\n atomic_json(OUT/'receipt.json',r)")
if stage.startswith('rolling'):
 native_name='engine_recipient_batch.so' if os.getenv('TL_RECIPIENT_BATCH')=='1' else ('engine_menu_bounded.so' if os.getenv('TL_MENU_BOUNDED')=='1' else 'engine_policy_projection.so')
 if os.getenv('TL_CAUSAL_ENGINE')=='1':
  if stage!='rolling_delivery' or os.getenv('TL_RECIPIENT_BATCH')!='1':raise ValueError('causal scheduler requires complete qualified bounded delivery')
  native_name='engine_causal_prefix.so' if os.getenv('TL_CAUSAL_V5_PACKET')=='1' else 'engine_causal_scheduler.so'
  if os.getenv('TL_CAUSAL_V5_VERIFY')=='1' and os.getenv('TL_CAUSAL_V5_PACKET')!='1':raise ValueError('V5 packet verification requires V5 packet')
 elif any(os.getenv(k)=='1' for k in ('TL_CAUSAL_RESIDENT','TL_CAUSAL_TRACE','TL_CAUSAL_CALLBACK_TRACE','TL_CAUSAL_V5_PACKET','TL_CAUSAL_V5_VERIFY')):raise ValueError('causal scheduler flags require causal engine')
 if os.getenv('TL_DEP_GROUPS')=='1':
  if stage!='rolling_delivery' or os.getenv('TL_RECIPIENT_BATCH')!='1' or os.getenv('TL_COOPERATIVE_SCORE_REUSE')!='1' or os.getenv('TL_CAUSAL_ENGINE')=='1':raise ValueError('dependency groups require WU08 protected delivery')
  native_name='engine_dependency_groups.so'
 elif os.getenv('TL_DEP_VERIFY')=='1':raise ValueError('dependency verification requires group engine')
 if os.getenv('TL_WITNESS')=='1':
  if os.getenv('TL_DEP_GROUPS')!='1' or stage!='rolling_delivery':raise ValueError('matured witness requires approved WU13')
  native_name='engine_matured_witness.so'
  if os.getenv('TL_RECOVERY_BOUNDARY')=='1':
   if os.getenv('TL_DETACHED_RECEIVED')!='1' or os.getenv('TL_TRAJECTORY')=='1':raise ValueError('recovery boundary requires received WU16 candidate')
   native_name='engine_recovery_boundary.so'
   if os.getenv('TL_COMPONENT_STATE')=='1':native_name='engine_component_state.so'
   if os.getenv('TL_LIFECYCLE_STATE')=='1':
    if os.getenv('TL_COMPONENT_STATE')!='1':raise ValueError('lifecycle state requires component recovery')
    native_name='engine_lifecycle_state.so'
    if os.getenv('TL_INFERENCE_STATE')=='1':native_name='engine_inference_state.so'
    if os.getenv('TL_STORAGE_STATE')=='1':native_name='engine_storage_state.so'
    if os.getenv('TL_NATIVE_RECONSTRUCT')=='1':native_name='engine_native_reconstruct.so'
    if os.getenv('TL_NATIVE_JOURNAL')=='1':native_name='engine_native_journal.so'
    if os.getenv('TL_COOPERATIVE_RECOVERY')=='1':native_name='engine_cooperative_recovery.so'
    if os.getenv('TL_UPSTREAM_RECOVERY')=='1':native_name='engine_upstream_recovery.so'
    if os.getenv('TL_WU39_NATIVE')=='1':
     if os.getenv('TL_UPSTREAM_RECOVERY')!='1':raise ValueError('WU39 optimizer requires WU37 parent')
     native_name='engine_wu39_optimized.so'
    if os.getenv('TL_WU40_BATCH')=='1':
     if os.getenv('TL_WU39_NATIVE')!='1':raise ValueError('WU40 requires WU39 parent')
     native_name='engine_wu40_batch.so'
     if os.getenv('TL_WU40_NATIVE_PROFILE')=='1':native_name='engine_wu40_native_profile.so'
 elif os.getenv('TL_WITNESS_VERIFY')=='1':raise ValueError('witness verification requires witness engine')
 if os.getenv('TL_TRAJECTORY')=='1':
  if os.getenv('TL_WITNESS')!='1' or os.getenv('TL_DEP_GROUPS')!='1' or stage!='rolling_delivery':raise ValueError('trajectory accumulator requires approved WU14')
  native_name='engine_matured_trajectory_selective.so' if os.getenv('TL_TRAJECTORY_SELECTIVE')=='1' else 'engine_matured_trajectory.so'
 elif os.getenv('TL_TRAJECTORY_VERIFY')=='1':raise ValueError('trajectory verification requires trajectory engine')
 if os.getenv('TL_RECIPIENT_BATCH')=='1' and (stage!='rolling_delivery' or os.getenv('TL_MENU_BOUNDED')!='1' or os.getenv('TL_MENU_EFFICIENT')!='1' or os.getenv('TL_RESEARCH_SPOOL')!='1'):raise ValueError('recipient batch requires bounded native menu and disk-backed delivery')
 one("D/'engine_protected_population.so',OUT=OUT",f"D/'warm_lifecycle/{native_name}',OUT=OUT")
 one("D/'engine_protected_population.so',D/'ARTIFACT_PINS.json'",f"D/'warm_lifecycle/{native_name}',D/'ARTIFACT_PINS.json'")
 one("  install_v5v7(ns)", """  install_v5v7(ns)
  sys.path.insert(0,str(D/'rolling120'))
  from runtime_window import install as install_window
  install_window(ns)""")
 one("P=C.c_void_p;I=C.c_int","from policy_routes import direct as direct_routes\ndirect_routes.install()\nP=C.c_void_p;I=C.c_int")
 anchor="nb=B('dl41_count',[P])(h);a=np.empty((nb,23),'i8');b=np.empty_like(a);assert B('dl41_read',[P,P,I])(h,ptr(a),nb);assert B('ml_read',[P,P,I])(h,ptr(b),nb);np.testing.assert_array_equal(a[:,:13],b[:,:13]);assert np.isin(a[:,0],fills).all()"
 replacement="nb=B('dl41_count',[P])(h);nr=B('hg_roll_count',[P])(h);a=np.empty((nr,23),'i8');b=np.empty_like(a);assert B('hg_roll_read',[P,P,P,I])(h,ptr(a),ptr(b),nr);np.testing.assert_array_equal(a[:,:13],b[:,:13]);assert np.isin(a[:,0],fills).all();roll=np.empty(7,'i8');assert B('hg_roll_stats',[P,P])(h,ptr(roll));assert not len(a) or np.all(a[:,1]>=q[n-1]['t']-120000);proof['rolling_native']=roll.tolist()"
 one("a=s.index('  lane_data={};refs={};proof=None')",f"patch({anchor!r},{replacement!r})\na=s.index('  lane_data={{}};refs={{}};proof=None')")
if stage in ('exact','shared','rolling_exact','rolling_plerci','rolling_delivery'):
 one('from protected_port import Protected,Prefix,FastHoldPort','from protected_port import Protected,Prefix,FastHoldPort\nfrom warm_lifecycle.downstream_exact import install as install_downstream\ninstall_downstream()')
if stage in ('rolling_plerci','rolling_delivery'):
 one('install_downstream()', 'install_downstream()\nfrom warm_lifecycle.downstream_exact import install_plerci\ninstall_plerci()')
if stage=='shared':
 one('from menu_port import Menus','from menu_port import Menus\nfrom native_shared_compute.shared_hold import SharedSource,SharedFastHoldPort,shared_design')
 one('  hold_port=FastHoldPort(lib,h,q,month,prefix=prefix)\n  corrective_hold=FastHoldPort(lib,corrective,q,month,prefix=prefix)','  share=SharedSource()\n  hold_port=SharedFastHoldPort(lib,h,q,month,prefix=prefix,shared=share)\n  corrective_hold=SharedFastHoldPort(lib,corrective,q,month,prefix=prefix,shared=share)')
 one('HoldPipeline=HoldPipeline,Menus=Menus','HoldPipeline=HoldPipeline,SharedSource=SharedSource,SharedFastHoldPort=SharedFastHoldPort,Menus=Menus')
one(" atomic_json(OUT/'receipt.json',r)"," r['warm_stage']=STAGE\n if STAGE!='reference':\n  from native_v5v7.fast import receipt as v5v7_receipt\n  r['native_v5v7']=v5v7_receipt()\n atomic_json(OUT/'receipt.json',r)".replace('STAGE',repr(stage)))
one(" atomic_json(OUT/'receipt.json',r)", " np.savez_compressed(OUT/'native_outputs.npz',fills=a[0],journal=a[1],account=a[2],orders=a[3],diag=a[4],actual_profit=a[5],loss=a[6],**ln)\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_HFT_CANONICAL_MENU')=='1':
 one('from menu_port import Menus','from menu_port import Menus\nfrom warm_lifecycle.stable_hft import install as install_stable_hft\ninstall_stable_hft()')
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.stable_hft import STATS as stable_stats\n r['stable_hft']=dict(stable_stats)\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_HFT_SHARE_LIVE')=='1':
 one('install_stable_hft()', 'install_stable_hft()\nfrom warm_lifecycle.stable_hft import install_shared_live\ninstall_shared_live()')
if stage=='rolling_delivery':
 one('from downstream import Downstream','from downstream import Downstream\nfrom warm_lifecycle.rolling_delivery import TimeBoundBlocks,RollingResearch,install_account\ninstall_account()')
 one('ChronologicalEngine=ChronologicalEngine,INITIAL=', 'ChronologicalEngine=TimeBoundBlocks,RollingResearch=RollingResearch,INITIAL=')
 one("  downstream=Downstream(lib,h,q,month,OUT/f'm{month:02}_{n}_downstream')","  downstream=Downstream(lib,h,q,month,OUT/f'm{month:02}_{n}_downstream')\n  streaming=RollingResearch(lib,h,q,menus,downstream.early,spool_path=OUT/'research_evidence.sqlite' if os.getenv('TL_RESEARCH_SPOOL')=='1' else None);downstream.rolling_research=streaming")
 one('   if end%(chunk*10)==1 or end==n:menus.advance(end)','   menus.advance(end)\n   streaming.capture(end)')
 one("    proof['original_lifecycle_recipients']=menus.receipt(n-1)","    streaming.checkpoint(OUT)\n    proof['original_lifecycle_recipients']=streaming.lifecycle_receipt()")
if os.getenv('TL_MENU_EFFICIENT')=='1':
 if stage!='rolling_delivery' or os.getenv('TL_RESEARCH_SPOOL')!='1':raise ValueError('requires disk-backed rolling delivery')
 one('install_account()', 'install_account()\nfrom warm_lifecycle.menu_efficiency import install as install_menu_efficiency\ninstall_menu_efficiency(bounded_native='+repr(os.getenv('TL_MENU_BOUNDED')=='1')+',report_cache='+repr(os.getenv('TL_MENU_REPORT_CACHE')=='1')+',batch_recipient='+repr(os.getenv('TL_RECIPIENT_BATCH')=='1')+')')
 if os.getenv('TL_MENU_REPORT_CACHE')=='1':
  one('install_account()', 'install_account()\nfrom warm_lifecycle.menu_efficiency import install_report_cache\nmenu_report_cache=install_report_cache()')
  one(" atomic_json(OUT/'receipt.json',r)", " r['report_key_cache']=menu_report_cache.cache_info()._asdict()\n atomic_json(OUT/'receipt.json',r)")
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.menu_efficiency import STATS as menu_stats\n r['menu_efficiency']=dict(menu_stats)\n atomic_json(OUT/'receipt.json',r)")
 one("    streaming.finish_spool(OUT)" if False else "    streaming.checkpoint(OUT)", "    streaming.checkpoint(OUT)\n    proof['native_menu_memory']=getattr(streaming,'menu_memory',None)")
if os.getenv('TL_DEP_NATIVE_PACKET')=='1':
 if os.getenv('TL_DEP_GROUPS')!='1' or os.getenv('TL_RESIDENT_HOLD_NATIVE')!='1' or os.getenv('TL_PACKET_TRANSPORT')!='allocated' or stage!='rolling_delivery':raise ValueError('dependency packets require protected WU16 allocated baseline')
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.dependency_packet import receipt as dep_packet_receipt\n r['dependency_packet']=dep_packet_receipt()\n atomic_json(OUT/'receipt.json',r)")
elif os.getenv('TL_DEP_DESTINATION')=='1' or os.getenv('TL_DEP_V21_RENEWAL')=='1':raise ValueError('destination/renewal requires native dependency packet')
if os.getenv('TL_DEP_GROUPS')=='1':
 one('  ns=callbacks();ACCEL(ns);port=', '  ns=callbacks();ACCEL(ns);dependency_install(ns,ENGINE);port=')
 one('from r132_native_connection import R132Runtime','from r132_native_connection import R132Runtime\nfrom warm_lifecycle.dependency_groups import install as dependency_install,r132_class\nR132Runtime=r132_class(R132Runtime)')
 one('ns=dict(base.ns,','ns=dict(base.ns,dependency_install=dependency_install,')
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.dependency_groups import receipt as dependency_receipt\n r['dependency_groups']=dependency_receipt(ns['ENGINE'])\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_WITNESS')=='1':
 one('  ns=callbacks();ACCEL(ns);dependency_install(ns,ENGINE);port=', '  ns=callbacks();ACCEL(ns);dependency_install(ns,ENGINE);witness_config(ENGINE);port=')
 one('from warm_lifecycle.dependency_groups import install as dependency_install,r132_class','from warm_lifecycle.dependency_groups import install as dependency_install,r132_class\nfrom warm_lifecycle.matured_witness import configure as witness_config')
 one('ns=dict(base.ns,dependency_install=dependency_install,','ns=dict(base.ns,dependency_install=dependency_install,witness_config=witness_config,')
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.matured_witness import receipt as witness_receipt\n r['matured_witness']=witness_receipt(ns['ENGINE'])\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_TRAJECTORY')=='1':
 trajectory_module='matured_trajectory_selective' if os.getenv('TL_TRAJECTORY_SELECTIVE')=='1' else 'matured_trajectory'
 one('  ns=callbacks();ACCEL(ns);dependency_install(ns,ENGINE);witness_config(ENGINE);port=', '  ns=callbacks();ACCEL(ns);dependency_install(ns,ENGINE);witness_config(ENGINE);trajectory_config(ENGINE);port=')
 one('from warm_lifecycle.matured_witness import configure as witness_config',f'from warm_lifecycle.matured_witness import configure as witness_config\nfrom warm_lifecycle.{trajectory_module} import configure as trajectory_config')
 one('ns=dict(base.ns,dependency_install=dependency_install,witness_config=witness_config,','ns=dict(base.ns,dependency_install=dependency_install,witness_config=witness_config,trajectory_config=trajectory_config,')
 one(" atomic_json(OUT/'receipt.json',r)", f" from warm_lifecycle.{trajectory_module} import receipt as trajectory_receipt\n r['matured_trajectory']=trajectory_receipt(ns['ENGINE'])\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_CAUSAL_ENGINE')=='1':
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.causal_phase import receipt as causal_receipt\n r['causal_scheduler']=causal_receipt(ns['ENGINE'])\n atomic_json(OUT/'receipt.json',r)")
 if os.getenv('TL_CAUSAL_TRACE')=='1':
  one('from downstream import Downstream','from downstream import Downstream\nfrom warm_lifecycle.causal_phase import phase as causal_phase')
  one('ns=dict(base.ns,Downstream=Downstream','ns=dict(base.ns,causal_phase=causal_phase,Downstream=Downstream')
  one("assert B('hg_forward_protected_pair',[P,P,I])(corrective,h,end)", "assert causal_phase('native_pair',B('hg_forward_protected_pair',[P,P,I]),corrective,h,end)")
  one('replay.commit_native_block(block)',"causal_phase('chronological_commit',replay.commit_native_block,block)")
  one('   menus.advance(end)\n   streaming.capture(end)',"   causal_phase('menus',menus.advance,end)\n   causal_phase('research_capture',streaming.capture,end)")
  one('FLUSH(lib,h,end,bank.count)',"causal_phase('trade_checkpoint',FLUSH,lib,h,end,bank.count)")
 if os.getenv('TL_CAUSAL_CALLBACK_TRACE')=='1':
  if os.getenv('TL_CAUSAL_TRACE')!='1':raise ValueError('callback tracing requires diagnostic mode')
  one('  ns=callbacks();ACCEL(ns);port=', '  ns=callbacks();ACCEL(ns);causal_callbacks(ns);port=')
  one('from downstream import Downstream','from downstream import Downstream\nfrom warm_lifecycle.causal_phase import install_callbacks as causal_callbacks,callback_receipt as causal_callback_receipt')
  one('ns=dict(base.ns,','ns=dict(base.ns,causal_callbacks=causal_callbacks,')
  one(" atomic_json(OUT/'receipt.json',r)", " r['causal_callback_timing']=causal_callback_receipt()\n atomic_json(OUT/'receipt.json',r)")
if any(os.getenv(k)=='1' for k in ('TL_MATH_LOCAL','TL_MATH_V21','TL_MATH_V18')):
 if stage!='rolling_delivery' or os.getenv('TL_COOPERATIVE_SCORE_REUSE')!='1':raise ValueError('specialist math requires the complete qualified protected path')
 one('  install_window(ns)', '  install_window(ns)\n  from warm_lifecycle.specialist_math import install as install_specialist_math\n  install_specialist_math(ns,compact)')
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.specialist_math import receipt as math_receipt\n r['specialist_math']=math_receipt()\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_POINTER_TRANSPORT')=='1':
 if stage!='rolling_delivery' or os.getenv('TL_FORMATION_REUSE')!='1':raise ValueError('address transport requires protected formation runtime')
 one('  install_formation_reuse(ns)', '  install_formation_reuse(ns)\n  from warm_lifecycle.pointer_transport import install as install_pointer_transport\n  install_pointer_transport(ns)')
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.pointer_transport import STATS as pointer_stats\n r['pointer_transport']=dict(pointer_stats)\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_OBSERVER_SCHEDULE')=='1':
 if stage!='rolling_delivery' or os.getenv('TL_MENU_EFFICIENT')!='1' or os.getenv('TL_MENU_BOUNDED')!='1' or os.getenv('TL_RESEARCH_SPOOL')!='1':raise ValueError('observer schedule requires original bounded disk-backed delivery')
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.observer_schedule import STATS as observer_stats\n r['observer_schedule']=dict(observer_stats)\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_RECIPIENT_BATCH')=='1':
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.recipient_batch import STATS as recipient_stats\n r['recipient_batch']=dict(recipient_stats)\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_SURFACE_COOP')=='1':
 one('from downstream import Downstream','from downstream import Downstream\nfrom warm_lifecycle.surface_coop import install as install_surface_coop\ninstall_surface_coop()')
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.surface_coop import STATS as surface_stats\n r['surface_coop']=dict(surface_stats)\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_HAZARD_COOP')=='1':
 one('from downstream import Downstream','from downstream import Downstream\nfrom warm_lifecycle.hazard_coop import install as install_hazard_coop\ninstall_hazard_coop()')
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.hazard_coop import STATS as hazard_stats\n r['hazard_coop']=dict(hazard_stats)\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_BOUNDED_FINAL')=='1':
 if stage!='rolling_delivery' or os.getenv('TL_RESEARCH_SPOOL')!='1':
  raise ValueError('Bounded reporting requires rolling_delivery plus disk spool')
 one('streaming.checkpoint(OUT)', 'streaming.finish_spool(OUT)')
 one("   proof['advanced_early_exit']=downstream.early_receipt(n-1)\n   proof['advanced_account_survivability']=downstream.account_receipt(menus.ids,out,n-1)",
     "   from warm_lifecycle.export_bounded import export as bounded_export\n   exported=bounded_export(OUT/'research_evidence.sqlite',OUT/'bounded_export',q,month,n-1,out,menus.ids)\n   proof['advanced_early_exit']=exported['early']\n   proof['advanced_account_survivability']=exported['account']")
if stage in ('exact','shared','rolling_exact','rolling_plerci','rolling_delivery'):
 one(" atomic_json(OUT/'receipt.json',r)" , " from warm_lifecycle.downstream_exact import STATS as dstats\n r['downstream_exact']=dict(dstats)\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_H06_PACKET')=='1':
 if os.getenv('TL_STATE_REUSE')!='1' or os.getenv('TL_GRID_INCREMENTAL')=='1':raise ValueError('H06 packet requires approved WU16 observer')
 one("install_hazard_prediction(os.getenv('TL_STATE_REUSE_VERIFY')=='1')","install_hazard_prediction(os.getenv('TL_STATE_REUSE_VERIFY')=='1')\nfrom warm_lifecycle.observer_packet import install as install_observer_packet\ninstall_observer_packet(os.getenv('TL_H06_VERIFY')=='1')")
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.observer_packet import STATS as h06_packet_stats\n r['observer_packet']=dict(h06_packet_stats)\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_WU21_CODEC')=='1':
 if os.getenv('TL_REPORT_CODEC_REUSE')=='1':raise ValueError('codec candidates are exclusive')
 one('from downstream import Downstream','from downstream import Downstream\nfrom warm_lifecycle.mature_codec import install as install_mature_codec\ninstall_mature_codec(os.getenv("TL_WU21_CODEC_VERIFY")=="1",os.getenv("TL_WU21_CODEC_TINY")=="1")')
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.mature_codec import STATS as mature_codec_stats\n r['mature_codec']=dict(mature_codec_stats)\n atomic_json(OUT/'receipt.json',r)")
one('from downstream import Downstream','from downstream import Downstream\nfrom warm_lifecycle.timing import install as install_timing\ninstall_timing()')
one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.timing import receipt as timing_receipt\n r['inclusive_stage_timing']=timing_receipt()\n atomic_json(OUT/'receipt.json',r)")
# Pin newly connected code and binaries as part of future restart witness.
one('scope=restart_scope(', "source_files.extend(x for folder in ('warm_lifecycle','speed9','speed10','coop_compute','native_dispatch','native_packets','native_source_packets','native_v5v7','rolling120','policy_routes') for x in (D/folder).iterdir() if x.is_file() and x.suffix in ('.py','.cpp','.so') and not x.name.startswith('test_'))\nscope=restart_scope(")
one('"TL_SPEED8_CAPSULE_INTERVAL")}', '"TL_SPEED8_CAPSULE_INTERVAL","TL_HFT_CANONICAL_MENU","TL_HFT_SHARE_LIVE","TL_RESEARCH_SPOOL","TL_BOUNDED_FINAL","TL_MENU_EFFICIENT","TL_MENU_BOUNDED","TL_MENU_REPORT_CACHE","TL_RECIPIENT_BATCH","TL_SURFACE_COOP","TL_SURFACE_VERIFY","TL_HAZARD_COOP","TL_HAZARD_COOP_VERIFY","TL_STATE_REUSE","TL_STATE_REUSE_VERIFY","TL_JIT_TIMING","TL_COMPILED_REUSE","TL_COMPILED_VERIFY","TL_FORMATION_REUSE","TL_FORMATION_VERIFY","TL_V17_SCORE_REUSE","TL_V17_SCORE_VERIFY","TL_COOPERATIVE_SCORE_REUSE","TL_COOPERATIVE_SCORE_VERIFY","TL_REPORT_CODEC_REUSE","TL_FEATURE_PACKET_REUSE","TL_FEATURE_PACKET_VERIFY","TL_OBSERVER_SCHEDULE","TL_OBSERVER_SCHEDULE_VERIFY","TL_POINTER_TRANSPORT","TL_POINTER_VERIFY","TL_CAUSAL_ENGINE","TL_CAUSAL_RESIDENT","TL_CAUSAL_TRACE","TL_CAUSAL_CALLBACK_TRACE","TL_CAUSAL_V5_PACKET","TL_CAUSAL_V5_VERIFY","TL_MATH_LOCAL","TL_MATH_V21","TL_MATH_V18","TL_MATH_VERIFY","TL_MATH_EARLY_THREADS","TL_DEP_GROUPS","TL_DEP_VERIFY","TL_WITNESS","TL_WITNESS_VERIFY","TL_WITNESS_BLOCKS","TL_TRAJECTORY","TL_TRAJECTORY_VERIFY","TL_TRAJECTORY_SELECTIVE","TL_RESIDENT_HOLD","TL_RESIDENT_HOLD_VERIFY","TL_RESIDENT_HOLD_NATIVE","TL_GRID_INCREMENTAL","TL_GRID_VERIFY","TL_MENU_PAYLOAD_REUSE","TL_V16_STATE_PACKET","TL_V16_STATE_VERIFY","TL_GRID_WITNESS_ONLY","TL_GRID_WITNESS_VERIFY","TL_DEP_NATIVE_PACKET","TL_DEP_DESTINATION","TL_DEP_V21_RENEWAL","TL_DEP_PACKET_VERIFY","TL_H06_PACKET","TL_H06_VERIFY","TL_WU21_CODEC","TL_WU21_CODEC_VERIFY","TL_WU21_CODEC_TINY","TL_WU46_RESIDENT","TL_WU46_BANK")}')
if os.getenv("TL_DETACHED_RECEIVED")=="1":
 if stage!="rolling_delivery" or os.getenv("TL_RESIDENT_HOLD_NATIVE")!="1" or os.getenv("TL_ATTACH_PROBE")=="1":raise ValueError("detached received probe requires WU16, no archive attachment")
 from warm_lifecycle.detached_start import patch_driver
 s=patch_driver(s)
elif os.getenv("TL_ATTACH_PROBE")=="1":
 if stage!="rolling_delivery" or os.getenv("TL_RESIDENT_HOLD_NATIVE")!="1":raise ValueError("attachment probe requires approved protected WU16")
 from warm_lifecycle.attach_start import patch_driver
 s=patch_driver(s)
if os.getenv('TL_WU40_PROFILE')=='1':
 one('from downstream import Downstream','from downstream import Downstream\nfrom warm_lifecycle.critical_profile import begin as wu40_begin,phase as wu40_phase,finish as wu40_finish')
 one('ns=dict(base.ns,','ns=dict(base.ns,wu40_begin=wu40_begin,wu40_phase=wu40_phase,wu40_finish=wu40_finish,')
 one('   j,end=block.start,block.end',r'   j,end=block.start,block.end\n   wu40_begin(j,end)')
 one("assert B('hg_forward_protected_pair',[P,P,I])(corrective,h,end)", "assert wu40_phase('native_pair',B('hg_forward_protected_pair',[P,P,I]),corrective,h,end)")
 one('replay.commit_native_block(block)',"wu40_phase('chronological_commit',replay.commit_native_block,block)")
 one('menus.advance(end)',"wu40_phase('menus',menus.advance,end)")
 one('streaming.capture(end)',"wu40_phase('research_capture',streaming.capture,end)")
 one('FLUSH(lib,h,end,bank.count)',"wu40_phase('trade_checkpoint',FLUSH,lib,h,end,bank.count)")
 one("  lane_data={};proof={}","  wu40_finish(OUT)\\n  lane_data={};proof={}")
if os.getenv('TL_WU48_SAMPLE')=='1':
 one('from downstream import Downstream','from downstream import Downstream\nfrom warm_lifecycle.wu48_sampler import start as wu48_start,finish as wu48_finish')
 one('ns=dict(base.ns,','ns=dict(base.ns,wu48_start=wu48_start,wu48_finish=wu48_finish,')
 one('   j,end=block.start,block.end',r'   j,end=block.start,block.end\n   wu48_start(OUT)')
 one("  lane_data={};proof={}","  wu48_finish(OUT)\\n  lane_data={};proof={}")
if os.getenv('TL_WU48_NATIVE_PACKET')=='1':
 one('  setup_forecasts()\n  from warm_lifecycle.wu44_observer_event import install as install_wu44','  setup_forecasts()\n  from warm_lifecycle.wu48_source_packet import install as wu48_packet_install\n  wu48_packet_install(ns)\n  from warm_lifecycle.wu44_observer_event import install as install_wu44')
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.wu48_source_packet import receipt as wu48_packet_receipt\n r['wu48_source_packet']=wu48_packet_receipt()\n atomic_json(OUT/'receipt.json',r)")
if os.getenv('TL_WU47_GROUP_ROUTE')=='1':
 one('  setup_forecasts()\n  from warm_lifecycle.wu44_observer_event import install as install_wu44','  setup_forecasts()\n  from warm_lifecycle.wu47_group_route import install as wu47_group_install\n  wu47_group_install()\n  from warm_lifecycle.wu44_observer_event import install as install_wu44')
 one(" atomic_json(OUT/'receipt.json',r)", " from warm_lifecycle.wu47_group_route import receipt as wu47_group_receipt\n r['wu47_group_route']=wu47_group_receipt()\n atomic_json(OUT/'receipt.json',r)")
sys.argv[0]=str(p)
if stage in ('profile','rolling_profile') or os.getenv('TL_FULL_PROFILE')=='1':
 import cProfile
 pr=cProfile.Profile();pr.enable()
 try:exec(compile(s,str(p),'exec'),dict(__file__=str(p),__name__='__main__'))
 finally:
  pr.disable();pr.dump_stats(os.getenv('TL_PROFILE_OUT',str(D/'warm_lifecycle/profile.pstats')))
else:exec(compile(s,str(p),'exec'),dict(__file__=str(p),__name__='__main__'))

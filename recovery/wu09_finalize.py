from pathlib import Path
import hashlib,json
import numpy as np
W=Path('work/lifecycle_population/warm_lifecycle');R=Path('recovery')
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(n):
    p=W/n;r=read(p/'receipt.json')
    rows=[json.loads(l) for l in (R/(n+'.log')).read_text().splitlines() if l.startswith('{')]
    first=next(x for x in rows if x['received']==125)['elapsed_s'];end=next(x for x in rows if x['received']==30000)['elapsed_s']
    t=list(map(float,(R/(n+'.time')).read_text().split()))
    assert len(t)==3 and all(v['cache_misses']==0 and v['cache_hits']>0 for v in r['compiled_reuse']['dispatchers'].values())
    return dict(quotes=r['quotes'],offers=r['offers'],settled_trades=r['entries'],elapsed_s=r['elapsed_s'],qps=r['quotes']/r['elapsed_s'],process_wall_s=t[0],cpu_user_s=t[1],cpu_system_s=t[2],first_125_s=first,final_engine_checkpoint_s=end,post_first_125_engine_qps=(r['quotes']-125)/(end-first),jit_wall_s=r['jit_compile_timing']['wall_seconds'],stage_timings=r['inclusive_stage_timing'],target_cache=r['compiled_reuse'])
controls=['wu09_control','wu09_control_repeat'];candidates=['wu09_transport_final','wu09_transport_repeat'];verify='wu09_transport_verify';preflight=['wu09_candidate_final','wu09_candidate_second','wu09_verify_final'];thread_runs=['wu09_thread_control','wu09_thread_candidate']
runs={n:load(n) for n in controls+candidates+[verify]+preflight+thread_runs if (W/n/'receipt.json').exists() and (R/(n+'.time')).stat().st_size>0}
parity={p.stem:read(p) for p in R.glob('wu09_*parity.log') if p.stat().st_size and p.read_text().lstrip().startswith('{')}
assert all(x['trades_exact'] and x['all_lifecycle_receipts_exact'] and x['canonical_hft_receipts_exact'] and x['native_arrays_exact']==17 for x in parity.values())
c=read(W/'wu09_transport_final/receipt.json')['feature_packet_reuse']
vr=read(W/verify/'receipt.json');v=vr['feature_packet_reuse'];form=vr['formation_reuse']
assert v['v12_geometry_fields_verified']==322*c['v12_geometry_packets']
assert v['v12_static_fields_verified']==631*c['v12_static_packets']
assert v['v16_state_fields_verified']==4452*c['v16_state_packets']
assert v['v16_static_fields_verified']==790*c['v16_static_packets']
assert c.get('v13_route_fallback',0)==0 and c['v13_route_packets']>0
assert c['v13_independent_route_calls_retained']==22*c['v13_route_packets']
assert c['v13_python_route_crossings_avoided']==21*c['v13_route_packets']
assert form['v13_static_events']==form['v13_static_verified'] and form['v14_static_events']==form['v14_static_verified']
assert (W/'wu08_score_only/trades.csv').read_bytes()==(W/'wu09_control/trades.csv').read_bytes()
with np.load(W/'wu08_score_only/native_outputs.npz',allow_pickle=False) as a,np.load(W/'wu09_control/native_outputs.npz',allow_pickle=False) as b:
    assert set(a.files)==set(b.files) and len(a.files)==17
    for k in a.files:assert a[k].dtype==b[k].dtype and a[k].shape==b[k].shape and a[k].tobytes()==b[k].tobytes(),k
f=max(runs[x]['qps'] for x in controls);ft=max(runs[x]['post_first_125_engine_qps'] for x in controls)
gains={x:{'whole_pct':100*(runs[x]['qps']/f-1),'tail_pct':100*(runs[x]['post_first_125_engine_qps']/ft-1)} for x in candidates if x in runs}
approved=len(gains)==2 and all(g['whole_pct']>0 and g['tail_pct']>0 for g in gains.values())
q=dict(wu='WU09',parent_commit='ac673caf213a23723b7aa6c49a5806f13dd87781',scope='30,000 contiguous August real Coinexx quotes with full protected inherited lifecycle; engineering speed/parity, not trading training or forward profitability.',restored_parent_archive_sha256='fc42c141b4daacf3af722f81ed2dd2f40560cb35f84358124d07c4e6d8d2761d',restored_parent_native_arrays_and_trades_exact=17,fixture=(R/'wu09_fixture.log').read_text(),mask_fixture=(R/'wu09_mask_fixture.log').read_text(),route_fixture=read(R/'wu09_route_fixture_final.log'),runs=runs,verification=v,formation_verification=form,candidate_counters=c,parity=parity,comparison_to_fastest_fresh_control=gains,engineering_approval=approved,notes=['Preserved WU08 formation geometry, V13 local head selection and quality reuse by extending the original adapter rather than replacing it. V16 only inner static method patched; existing mask adapter preserved.','Initial preflight detected inherited operational subclass and prior formation wrapper (failed before engine processing). First successful candidate and verification also identified actual float64 policy transport, triggering safe original V13 fallback; then added exact NumPy conversion of the needed 40 fields and reran. Preflight timing is kept separately; no claim that the native route packet ran in those preflight cases.','Whole throughput includes terminal reporting. Engine-tail excludes first 125 quotes and terminal export; elapsed timestamps rounded to milliseconds. Verify instrumentation excluded from speed gate.','The float64 production V13 message is converted once with original NumPy cast for its needed 40 fields; 22 original stream calls remain in order. No new models, no rounding, no quote duplication, no financial results claim.'])
if (R/'wu09_microbench.json').exists() and (R/'wu09_microbench.json').stat().st_size:q['microbench']=read(R/'wu09_microbench.json')
if (R/'wu09_route_fixture_final_bench.log').exists() and (R/'wu09_route_fixture_final_bench.log').stat().st_size:
    q['paired_route_microbench']=read(R/'wu09_route_fixture_final_bench.log')
q['thread_control_probe']={'late_thread_env_openblas_threads':9,'early_blas_omp_mkl_env_openblas_threads':1,'scope':'fresh process Numba import before vs after environment pin'}
q['thread_comparisons']={n:{'exact_parity':n+'_parity' in parity,'whole_pct_vs_original_control':100*(runs[n]['qps']/f-1),'tail_pct_vs_original_control':100*(runs[n]['post_first_125_engine_qps']/ft-1)} for n in thread_runs if n in runs}
if all(n in runs and n+'_parity' in parity for n in thread_runs):
    q['thread_pinned_feature_gain_pct']=100*(runs['wu09_thread_candidate']['qps']/runs['wu09_thread_control']['qps']-1)
    q['thread_pinned_feature_tail_gain_pct']=100*(runs['wu09_thread_candidate']['post_first_125_engine_qps']/runs['wu09_thread_control']['post_first_125_engine_qps']-1)
q['preferred_flags']=['TL_STATE_REUSE=1','TL_FORMATION_REUSE=1','TL_COMPILED_REUSE=1','TL_V17_SCORE_REUSE=1','TL_COOPERATIVE_SCORE_REUSE=1','TL_REPORT_CODEC_REUSE=0',f'TL_FEATURE_PACKET_REUSE={int(approved)}']
files=['launch.py','formation_reuse.py','feature_packet.cpp','feature_packet_reuse.py','_feature_packet.so','test_feature_packet_reuse.py','test_v13_route_packet.py','test_v16_mask_packet.py']
q['source_and_native_sha256']={n:sha(W/n) for n in files}
(W/'QC_20261218_WU09.json').write_text(json.dumps(q,indent=2)+'\n')
p=W/'README_WU09.md';s=p.read_text().split('\n## Protected replay performance')[0]
s+='\n## Protected replay performance\n\n| Run | Processing seconds | Complete quotes/sec | Engine tail quotes/sec (125 to 30k) |\n|---|---:|---:|---:|\n'
for k in controls+candidates+thread_runs:
    if k not in runs:continue
    r=runs[k];s+=f"| {k} | {r['elapsed_s']:.3f} | {r['qps']:.2f} | {r['post_first_125_engine_qps']:.2f} |\n"
s+=f"\nStrict two-candidate speed gate vs both fresh controls: {approved}. Candidate gains: {json.dumps(gains)}. All completed protected replay comparisons (including direct verification) retain source and lifecycle outputs, 17 native arrays, 267 offers and 41 trades. V13 route packet retained {c['v13_independent_route_calls_retained']:,} independent original calls and avoided {c['v13_python_route_crossings_avoided']:,} Python crossings. V16 reused {c['v16_duplicate_state_builds_avoided']:,} original duplicate state-feature builds; all state-specific matrix/inference calls unchanged.\n"
if q['thread_comparisons']:
    s+='\nEarly BLAS/OMP/MKL pin results (run-specific parity and performance, not generalized approval): '+json.dumps(q['thread_comparisons'])+'. Early environment control is executed outside Python, before Numba import. No numerical behavior change accepted without original lifecycle parity.\n'
if 'paired_route_microbench' in q:s+='\nPaired V13 route fixture gain vs WU08 formation transport: '+str(round(q['paired_route_microbench']['speed_gain_pct'],2))+' percent; each stream carries independent matured state.\n'
if 'microbench' in q:s+='\nIsolated static callback AB/BA median gains against WU08 (eight active folds plus January): '+str({k:round(x['median_gain_pct'],2) for k,x in q['microbench'].items()})+' percent; no trading-bot throughput extrapolation.\n'
p.write_text(s)
print(json.dumps(dict(gains=gains,approved=approved,counters=c,verification=v,formation=form),indent=2))

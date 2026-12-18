import json
from pathlib import Path
W=Path('work/lifecycle_population/warm_lifecycle');R=Path('recovery')
names=['wu12_control','wu12_verify','wu12_candidate']
for n in ('wu12_early','wu12_threads4','wu12_control_repeat','wu12_threads4_repeat'):
 if (W/n/'receipt.json').exists():names.append(n)
runs={}
for name in names:
 p=W/name
 assert (p/'receipt.json').exists(),name
 if name!='wu12_control':
  parity=json.loads((p/'parity.json').read_text())
  assert parity['trades_exact'] and parity['native_arrays_exact']==17 and parity['all_lifecycle_receipts_exact']
 wall,user,sys=map(float,(R/(name+'.time')).read_text().split())
 checkpoints=[json.loads(x) for x in (R/(name+'.log')).read_text().splitlines() if x.startswith('{"month"')]
 first,last=checkpoints[0],checkpoints[-1];assert first['received']==125 and last['received']==30000
 r=json.loads((p/'receipt.json').read_text())
 runs[name]=dict(elapsed_wall_s=wall,cpu_s=user+sys,whole_qps=30000/wall,engine_elapsed_s=last['elapsed_s'],initial_125_s=first['elapsed_s'],tail_qps=29875/(last['elapsed_s']-first['elapsed_s']),offers=last['offers'],settled_trades=last['closed_trades'],exact_parity=True,diagnostic=name=='wu12_verify',specialist_math=r.get('specialist_math'))
 assert last['offers']==267 and last['closed_trades']==41
v=runs['wu12_verify']['specialist_math']
assert v['local_verified']==v['local_static_rows']>0
assert v['local_cluster_verified']==v['local_cluster_certified']>0
assert v['v21_stage_verified']==v['v21_renewal_verified']==v['v21_renewal_reuses']>0
assert v['v21_mix_verified']==v['v21_mix_calls']>0
assert v['v18']['calls']['v18_native']==v['v18']['calls']['v18_parity']>0
assert v['v18']['calls']['v18_teach_parity']>0
for name in ('wu12_candidate','wu12_early','wu12_threads4','wu12_threads4_repeat'):
 if name not in runs:continue
 a=runs[name]['specialist_math']
 for k in ('local_static_rows','local_cluster_certified','local_empty_products_avoided','local_basis_avoided','local_fusion_reuses','v21_renewal_reuses','v21_mix_calls','v21_center_norm_rows_reused'):
  assert a[k]==v[k],(k,a[k],v[k])
 assert a['v18']['calls']['v18_native']==v['v18']['calls']['v18_native']
controls=[runs[k] for k in names if k in ('wu12_control','wu12_control_repeat')]
candidates=[runs[k] for k in names if k in ('wu12_threads4','wu12_threads4_repeat')]
gates={name:dict(whole_beats_all_controls=all(runs[name]['whole_qps']>c['whole_qps'] for c in controls),tail_beats_all_controls=all(runs[name]['tail_qps']>c['tail_qps'] for c in controls)) for name in names if name in ('wu12_candidate','wu12_early','wu12_threads4','wu12_threads4_repeat')}
approved=len(controls)==len(candidates)==2 and all(all(gates[k].values()) for k in ('wu12_threads4','wu12_threads4_repeat'))
j=dict(work_unit='WU12',approved=approved,baseline='WU08 complete protected runtime; WU09/WU10/WU11 opt-ins off',candidate_flags=['TL_MATH_LOCAL','TL_MATH_V21','TL_MATH_V18','TL_MATH_EARLY_THREADS'],runs=runs,gates=gates,direct_verify=v,fixture=dict(cluster=json.loads((R/'wu12_cluster_fixture.log').read_text()),renewal=json.loads((R/'wu12_renewal_fixture.log').read_text())),exact_comparison=json.loads((W/'wu12_verify'/'parity.json').read_text()),scope='Fixed contiguous first 30,000 August Coinexx quotes, source-preserving engineering parity and speed only. Not full population or live out-of-sample validation.',decisions=['Local singleton retains exact selected matrix multiplication, original adaptive online state and all output fields. Exact static basis and fusion probability reused per row; cached current-row probability from original computation. Native closest-cluster selection uses conservative rounding-error margin and routes ambiguous/nonfinite/unqualified queries through original KMeans. All exercised labels independently compared; synthetic tie and domain cases fallback.', 'V21 original native forest retained. Reuse fixed centroid norms, frozen renewal score packets and original immutable calibration rows. Exact original scalar correction, same wait-state update; independent original stage oracle.', 'V18 reconnects existing verified native packet to the actual live owner; preserved cohort/probe/policy updates, teacher calls, frozen independent predictors, exact original threshold memory layout.', 'Initial V21 calibration integration encountered preexisting Cal wrapper; corrected to use its original .loc API. No original source or WU08 default changed.','The original launcher set intended thread counts after some numerical imports. Compared early one-thread and four-thread BLAS allocation independently of trading equations; do not promote a thread mode that fails protected parity or reliable speed.','No new training, changed trade logic, shadow teacher, rounding, or historical trade cache.'])
(W/'QC_20261218_WU12.json').write_text(json.dumps(j,indent=2)+'\n')
print(json.dumps(dict(runs={n:{k:v[k] for k in ('whole_qps','tail_qps','elapsed_wall_s','diagnostic')} for n,v in runs.items()},gates=gates,approved=approved,verification=j['direct_verify']),indent=2))

import json
from pathlib import Path
W=Path('work/lifecycle_population/warm_lifecycle');R=Path('recovery')
names=['wu14_control','wu14_verify','wu14_candidate']
for n in ('wu14_cache_only','wu14_candidate_repeat','wu14_control_repeat'):
 if (W/n/'receipt.json').exists():names.append(n)
runs={}
reference=json.loads((W/'wu14_control/receipt.json').read_text())
for name in names:
 p=W/name;r=json.loads((p/'receipt.json').read_text())
 wall,user,sys=map(float,(R/(name+'.time')).read_text().split())
 checkpoints=[json.loads(x) for x in (R/(name+'.log')).read_text().splitlines() if x.startswith('{"month"')]
 first,last=checkpoints[0],checkpoints[-1]
 assert first['received']==125 and last['received']==30000 and last['offers']==267 and last['closed_trades']==41
 assert r['dependency_groups']==reference['dependency_groups'],'WU13 dependency group behavior'
 if name!='wu14_control':
  parity=json.loads((p/'parity.json').read_text())
  assert parity['trades_exact'] and parity['native_arrays_exact']==17 and parity['all_lifecycle_receipts_exact']
 runs[name]=dict(elapsed_wall_s=wall,cpu_s=user+sys,whole_qps=30000/wall,engine_elapsed_s=last['elapsed_s'],initial_125_s=first['elapsed_s'],tail_qps=29875/(last['elapsed_s']-first['elapsed_s']),offers=last['offers'],settled_trades=last['closed_trades'],exact_parity=True,diagnostic=name=='wu14_verify',matured_witness=r.get('matured_witness'))
v=runs['wu14_verify']['matured_witness'];lanes=v['lanes'];work=v['work']
assert all(x['verified']==x['requests']>0 and x['fallbacks']==0 for x in lanes.values())
assert all(x['witness_hits']+x['witness_builds']==x['requests'] for x in lanes.values())
totals={k:sum(x[k] for x in lanes.values()) for k in next(iter(lanes.values()))}
totals['new_quote_visits']=work['new_quote_visits'];totals['avoided_quote_visits']=totals['original_quote_visits']-totals['new_quote_visits']
totals['quote_visit_reduction_pct']=100*totals['avoided_quote_visits']/totals['original_quote_visits']
assert totals['verified']==21828 and totals['witness_hits']==13454 and totals['avoided_quote_visits']==2051874
for name in names:
 if name in ('wu14_control','wu14_control_repeat','wu14_verify'):continue
 got=runs[name]['matured_witness']
 for k,x in lanes.items():
  assert all(got['lanes'][k][key]==x[key] for key in ('requests','witness_hits','witness_builds','fallbacks','original_quote_visits'))
 assert got['work']['maximum_observation_age_ms']==work['maximum_observation_age_ms']
 if got['blocks']:assert got['work']==work
pairs=[('wu14_control','wu14_candidate')]
if all(n in runs for n in ('wu14_control_repeat','wu14_candidate_repeat')):pairs.append(('wu14_control_repeat','wu14_candidate_repeat'))
gates=[dict(control=a,candidate=b,whole_pct=100*(runs[b]['whole_qps']/runs[a]['whole_qps']-1),tail_pct=100*(runs[b]['tail_qps']/runs[a]['tail_qps']-1)) for a,b in pairs]
approved=len(gates)==2 and all(g['whole_pct']>0 and g['tail_pct']>0 for g in gates)
fixture=(R/'wu14_fixture.log').read_text();assert 'capacity pressure:' in fixture
j=dict(work_unit='WU14',protected_parent='WU13',approved=approved,runs=runs,speed_gates=gates,exact_comparison=json.loads((W/'wu14_verify/parity.json').read_text()),direct_verify=v,workload=totals,fixture=fixture,scope='Fixed contiguous 30,000 real Coinexx August quotes for source-preserving engineering throughput and parity only; no fitting or full-population/walk-forward evaluation.',decisions=['Per-owner 120-second bounded completed-witness and quote-block service. Cache keyed by actual received fill with first strictly post-window quote and prefix checks; no use for incomplete, future, expired, unsupported or foreign-source queries. First-post-window gap included. Both stores independently expire and cap at 4096 items, fallback is original.', 'V12/V13/V14/V15/V17 share original clamped directional extrema and validity. V13 separate counterfactual neighbor time gates remain. V19 preserves raw peak floor, first 1s/5s direction and maturity; V20/V21 still consume the original stage outputs. V12 independent excursion, first-passage and duration labels retain their original calculation. No specialist learner is shared.', 'Direct replay verification compared each of the 21,828 returned witnesses against original C++ computations; WU13 dependency receipt unchanged. Workload counts are quote inspections for the common path witness only (not entire runtime); diagnostic recomputation excluded from timing credit. Blocks contain only exact integer extrema, gaps and indexing; no probability or realized-profit logic changed.', 'Independent randomized, temporal-boundary, owner-isolation, incomplete-prefix, expiry and capacity-pressure fixtures retained. Checked cache-only and block+cache domains in the fixture.'])
(W/'QC_20261218_WU14.json').write_text(json.dumps(j,indent=2)+'\n')
print(json.dumps(dict(runs={n:{k:v[k] for k in ('whole_qps','tail_qps','elapsed_wall_s','diagnostic')} for n,v in runs.items()},gates=gates,approved=approved,workload=totals),indent=2))

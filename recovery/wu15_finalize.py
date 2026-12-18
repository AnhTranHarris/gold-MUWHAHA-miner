import json
from pathlib import Path
W=Path('work/lifecycle_population/warm_lifecycle');R=Path('recovery')
names=['wu15_control','wu15_verify','wu15_candidate']
for n in ('wu15_selective_verify','wu15_selective_candidate','wu15_selective_candidate_repeat','wu15_control_repeat'):
 if (W/n/'receipt.json').exists():names.append(n)
runs={}
reference=json.loads((W/'wu15_control/receipt.json').read_text())
for name in names:
 p=W/name;r=json.loads((p/'receipt.json').read_text())
 wall,user,sys=map(float,(R/(name+'.time')).read_text().split())
 checkpoints=[json.loads(x) for x in (R/(name+'.log')).read_text().splitlines() if x.startswith('{"month"')]
 first,last=checkpoints[0],checkpoints[-1]
 assert first['received']==125 and last['received']==30000 and last['offers']==267 and last['closed_trades']==41
 assert r['dependency_groups']==reference['dependency_groups'],'WU13 dependency group behavior'
 assert r['matured_witness']==reference['matured_witness'],'WU14 matured witness behavior'
 if name!='wu15_control':
  parity=json.loads((p/'parity.json').read_text())
  assert parity['trades_exact'] and parity['native_arrays_exact']==17 and parity['all_lifecycle_receipts_exact']
 runs[name]=dict(elapsed_wall_s=wall,cpu_s=user+sys,whole_qps=30000/wall,engine_elapsed_s=last['elapsed_s'],initial_125_s=first['elapsed_s'],tail_qps=29875/(last['elapsed_s']-first['elapsed_s']),offers=last['offers'],settled_trades=last['closed_trades'],exact_parity=True,diagnostic=name.endswith('_verify'),matured_trajectory=r.get('matured_trajectory'))
v=runs['wu15_verify']['matured_trajectory'];lanes=v['lanes'];work=v['work']
assert all(x['verified']==x['requests']>0 and x['fallbacks']==0 for x in lanes.values())
totals={k:sum(x[k] for x in lanes.values()) for k in next(iter(lanes.values()))}
totals['new_visits']=work['new_visits'];totals['avoided_visits']=totals['original_visits']-totals['new_visits']
totals['visit_reduction_pct']=100*totals['avoided_visits']/totals['original_visits']
assert totals['verified']==3392 and totals['hits']==882 and totals['avoided_visits']==100596
for name in ('wu15_candidate',):
 got=runs[name]['matured_trajectory']
 for k,x in lanes.items():
  assert all(got['lanes'][k][key]==x[key] for key in ('requests','hits','builds','fallbacks','original_visits'))
 assert got['work']==work
selective=None;selective_totals=None
if 'wu15_selective_verify' in runs:
 selective=runs['wu15_selective_verify']['matured_trajectory']
 sl=selective['lanes'];sw=selective['work']
 assert all(x['verified']==x['hits']+x['builds'] and x['requests']==x['hits']+x['builds']+x['fallbacks'] for x in sl.values())
 assert sl['v18']['builds']==0 and sl['v18']['hits']==lanes['v18']['hits']
 assert all(sl[k]['requests']==lanes[k]['requests'] and sl[k]['original_visits']==lanes[k]['original_visits'] for k in sl)
 selective_totals={k:sum(x[k] for x in sl.values()) for k in next(iter(sl.values()))}
 selective_totals['new_visits']=sw['new_visits']+sw['fallback_visits']
 selective_totals['avoided_visits']=selective_totals['original_visits']-selective_totals['new_visits']
 selective_totals['visit_reduction_pct']=100*selective_totals['avoided_visits']/selective_totals['original_visits']
 assert selective_totals['avoided_visits']==totals['avoided_visits']
 for n in ('wu15_selective_candidate','wu15_selective_candidate_repeat'):
  if n not in runs:continue
  got=runs[n]['matured_trajectory']
  for k,x in sl.items():
   assert all(got['lanes'][k][key]==x[key] for key in ('requests','hits','builds','fallbacks','original_visits'))
  assert got['work']==sw
pairs=[('wu15_control','wu15_candidate')]
if 'wu15_selective_candidate' in runs:pairs.append(('wu15_control','wu15_selective_candidate'))
if all(n in runs for n in ('wu15_control_repeat','wu15_selective_candidate_repeat')):pairs.append(('wu15_control_repeat','wu15_selective_candidate_repeat'))
gates=[dict(control=a,candidate=b,whole_pct=100*(runs[b]['whole_qps']/runs[a]['whole_qps']-1),tail_pct=100*(runs[b]['tail_qps']/runs[a]['tail_qps']-1)) for a,b in pairs]
sg=[g for g in gates if 'selective' in g['candidate']]
approved=len(sg)==2 and all(g['whole_pct']>0 and g['tail_pct']>0 for g in sg)
fixture=(R/'wu15_fixture.log').read_text();assert 'capacity pressure' in fixture
selective_fixture=(R/'wu15_selective_fixture.log').read_text() if selective else None
j=dict(work_unit='WU15',protected_parent='WU14',approved=approved,runs=runs,speed_gates=gates,exact_comparison=json.loads((W/'wu15_verify/parity.json').read_text()),direct_verify=v,workload=totals,selective_verify=selective,selective_workload=selective_totals,fixture=fixture,selective_fixture=selective_fixture,scope='Fixed contiguous 30,000 real Coinexx August quotes for protected engineering throughput and parity only; no fitting or full-population/walk-forward evaluation.',decisions=['Host reset restored all 22 checksum-pinned predecessor archives and WU14; pinned numerical packages reinstalled from prior chain. Original August tape remained unchanged. Fresh WU14 control matches archived approved WU14 trades, 17 native arrays and WU13/WU14 receipts.', 'V12 and V18 receive separate original targets from the same completed-fill accumulator. V12 own 5s/15s peaks, -100000 floor, 30001 timing sentinel and positive duration; V18 six horizon peaks, INT32_MIN floor, 31000 timing sentinel, positive occurrence count and peak time. Shared primitive price differences, first passage and trough/peak recurrence preserve exact casts and tie rules.', 'Per-owner source-bound, 120-second/4096-entry cache, same-fill identity and strict post-horizon witness checks; no incomplete prefix hits, quote tape or future price reads. Unsupported/expired queries take original routines. WU14 and WU13 unchanged.', 'The all-fill candidate did not pass its initial speed gate. The selective variant avoids constructing V12 packets for invalid labels and avoids all V18-only target packet builds, falling back to the intact specialist code. Approval requires two positive selective timing comparisons.', 'Independent fixture compared both original formats, including sparse, extreme sentinel, exact horizons, tied timestamps, expiry, owner isolation and pressure. Full diagnostic replay independently compares every returned native V12 and V18 packet against original loops (integer and floating bytes). Workload counts are linear accumulator quote visits, not total engine instruction counts.'])
(W/'QC_20261218_WU15.json').write_text(json.dumps(j,indent=2)+'\n')
print(json.dumps(dict(runs={n:{k:v[k] for k in ('whole_qps','tail_qps','elapsed_wall_s','diagnostic')} for n,v in runs.items()},gates=gates,approved=approved,workload=totals,selective_workload=selective_totals),indent=2))

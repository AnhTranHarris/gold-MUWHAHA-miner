import json
from pathlib import Path
W=Path('work/lifecycle_population/warm_lifecycle');R=Path('recovery')
names=['wu13_control','wu13_verify','wu13_candidate']
for n in ('wu13_control_repeat','wu13_candidate_repeat'):
 if (W/n/'receipt.json').exists():names.append(n)
runs={}
for name in names:
 p=W/name;r=json.loads((p/'receipt.json').read_text())
 wall,user,sys=map(float,(R/(name+'.time')).read_text().split())
 checkpoints=[json.loads(x) for x in (R/(name+'.log')).read_text().splitlines() if x.startswith('{"month"')]
 first,last=checkpoints[0],checkpoints[-1]
 assert first['received']==125 and last['received']==30000
 if name!='wu13_control':
  parity=json.loads((p/'parity.json').read_text())
  assert parity['trades_exact'] and parity['native_arrays_exact']==17 and parity['all_lifecycle_receipts_exact']
 assert last['offers']==267 and last['closed_trades']==41
 runs[name]=dict(elapsed_wall_s=wall,cpu_s=user+sys,whole_qps=30000/wall,engine_elapsed_s=last['elapsed_s'],initial_125_s=first['elapsed_s'],tail_qps=29875/(last['elapsed_s']-first['elapsed_s']),offers=last['offers'],settled_trades=last['closed_trades'],exact_parity=True,diagnostic=name=='wu13_verify',dependency_groups=r.get('dependency_groups'))
v=runs['wu13_verify']['dependency_groups'];assert all(x['geometry_reused']==x['geometry_verified']>0 for x in v.values())
assert sum(x['crossings_avoided'] for x in v.values())==2093
assert sum(x['geometry_reused'] for x in v.values())==5031
assert all(runs['wu13_candidate']['dependency_groups'][k]['rows']==v[k]['rows'] for k in v)
pairs=[('wu13_control','wu13_candidate')]
if all(n in runs for n in ('wu13_control_repeat','wu13_candidate_repeat')):pairs.append(('wu13_control_repeat','wu13_candidate_repeat'))
gates=[dict(control=a,candidate=b,whole_pct=100*(runs[b]['whole_qps']/runs[a]['whole_qps']-1),tail_pct=100*(runs[b]['tail_qps']/runs[a]['tail_qps']-1)) for a,b in pairs]
# Require repeat confirmation and both wall and warm tail gains on both pairs.
approved=len(gates)==2 and all(g['whole_pct']>0 and g['tail_pct']>0 for g in gates)
j=dict(work_unit='WU13',protected_parent='WU08',approved=approved,runs=runs,speed_gates=gates,exact_comparison=json.loads((W/'wu13_verify/parity.json').read_text()),direct_verify=v,fixture=(R/'wu13_group_fixture.log').read_text().strip(),scope='Fixed contiguous August 30,000-quote real-tick engineering parity and throughput only; no training or full-population forward validation.',decisions=['V19 V20 V21 retain actual owners and row order. All frontier packet decisions complete before stage admissions and maturity. V20 specifically binds the active R132 receiver, and V21 the original R145 callback owner.', 'V19 shares common 64-feature bar and flow geometry only within one frontier; V20 shares 72 hazard features only at identical received frontier; V21 consumes 96 same-origin V18 morphology features, guarded by identity and direct bitwise check.', 'No cross-frontier hydration, rounding, policy or weight changes. Existing full original runner remains default; candidate opt-in.', 'Two startup wiring failures were resolved: import order and locating original R132 callback behind inherited constructor wrappers. No trading result from either failed startup was used.', 'A small ABI fixture compiled during the first candidate timed run; repeat independently if first pair passes. No other benchmark ran concurrently.'])
(W/'QC_20261218_WU13.json').write_text(json.dumps(j,indent=2)+'\n')
print(json.dumps(dict(runs={n:{k:v[k] for k in ('whole_qps','tail_qps','elapsed_wall_s','diagnostic')} for n,v in runs.items()},gates=gates,approved=approved),indent=2))

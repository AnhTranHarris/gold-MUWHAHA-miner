import json,subprocess
from pathlib import Path
W=Path('work/lifecycle_population/warm_lifecycle');R=Path('recovery')
names=['wu11_control','wu11_resident','wu11_resident_trace','wu11_control_trace','wu11_prefix_verify','wu11_prefix']
for n in ('wu11_control_repeat','wu11_prefix_repeat'):
 if (W/n/'receipt.json').exists():names.append(n)
runs={}
for name in names:
 p=W/name
 assert (p/'receipt.json').is_file(),name
 if name!='wu11_control':
  parity=subprocess.check_output(['python',str(W/'compare_state_reuse.py'),str(W/'wu11_control'),str(p)],text=True)
  (R/(name+'_parity.log')).write_text(parity)
 wall,user,sys=map(float,(R/(name+'.time')).read_text().split())
 checkpoints=[json.loads(x) for x in (R/(name+'.log')).read_text().splitlines() if x.startswith('{"month"')]
 first,last=checkpoints[0],checkpoints[-1];assert first['received']==125 and last['received']==30000
 r=json.loads((p/'receipt.json').read_text())
 runs[name]=dict(elapsed_wall_s=wall,cpu_s=user+sys,whole_qps=30000/wall,engine_elapsed_s=last['elapsed_s'],initial_125_s=first['elapsed_s'],tail_qps=29875/(last['elapsed_s']-first['elapsed_s']),offers=last['offers'],settled_trades=last['closed_trades'],exact_parity=True,diagnostic=('trace' in name or 'verify' in name),causal_scheduler=r.get('causal_scheduler'),causal_callback_timing=r.get('causal_callback_timing'))
 assert last['offers']==267 and last['closed_trades']==41
v=runs['wu11_prefix_verify']['causal_scheduler']['v5_projection']
assert v['packets']==v['verified_packets']>0
t=runs['wu11_prefix']['causal_scheduler']['v5_projection']
assert t['packets']==v['packets'] and t['verified_packets']==0
for k in ('historical_rows_shared','duplicate_probe_inspections_avoided'):assert t[k]==v[k]>0
control=[runs[n] for n in ('wu11_control','wu11_control_repeat') if n in runs]
gates={}
for name in ('wu11_resident','wu11_prefix','wu11_prefix_repeat'):
 if name not in runs:continue
 r=runs[name]
 gates[name]=dict(whole_beats_all_controls=all(r['whole_qps']>c['whole_qps'] for c in control),tail_beats_all_controls=all(r['tail_qps']>c['tail_qps'] for c in control),control_count=len(control),approved=False)
# No default promotion until the entire two-control/two-candidate speed gate passes.
approved=len(control)==2 and 'wu11_prefix_repeat' in gates and all(gates[n]['whole_beats_all_controls'] and gates[n]['tail_beats_all_controls'] for n in ('wu11_prefix','wu11_prefix_repeat'))
for n in ('wu11_prefix','wu11_prefix_repeat'):
 if n in gates:gates[n]['approved']=approved
trace=runs['wu11_resident_trace']['causal_scheduler']['native']
cb=runs['wu11_control_trace']['causal_callback_timing']
j=dict(work_unit='WU11',approved_runtime='WU08 full protected foundation' if not approved else 'WU11 optional native prefix + resident scheduler qualified on fixed engineering population; maintain WU08 rollback',candidate_approval=approved,runs=runs,gates=gates,exact_comparison=json.loads((W/'wu11_prefix_verify'/'parity.json').read_text()),direct_prefix_verification=v,profile=dict(actual_share_native_pair=trace['actual_advance']['wall_seconds']/trace['pair_total']['wall_seconds'],callback_paths=len(cb),callback_calls=sum(x['calls'] for x in cb.values()),exclusive_callback_wall_s=sum(x['exclusive_wall_s'] for x in cb.values())),scope='Fixed contiguous first 30,000 real August Coinexx quotes; not a random sample, not nine-month replay. Engineering parity/throughput only. No model training, new trade rules, profit claim or live walk-forward validation.',decisions=['Native owner selection transfers 83 mechanically enumerated context slots with ambient restoration per block. Actual advance, issued-side handoff, observer advance, then matured evidence delivery retained in order.', 'V5 and Local share only one stack-lifetime, identically filtered and ordered matured source packet. Original sequence scanner, callback ABIs, predictors, separate adaptive states and output checks retained.', 'No causal extrapolation beyond received frontier; no rounding or cross-quote prefix cache.', 'Diagnostic instrumentation excluded from throughput approval. Opt-in scheduler/prefix flags remain off unless separately approved; original control always available.'])
(W/'QC_20261218_WU11.json').write_text(json.dumps(j,indent=2)+'\n')
print(json.dumps(dict(runs={k:{x:v[x] for x in ('whole_qps','tail_qps','elapsed_wall_s','offers','settled_trades','diagnostic')} for k,v in runs.items()},gates=gates,verification=v,profile=j['profile']),indent=2))

import json,subprocess
from pathlib import Path
W=Path('work/lifecycle_population/warm_lifecycle');R=Path('recovery')
names=['wu10_control','wu10_control_repeat','wu10_candidate','wu10_pointer_final','wu10_verify']
runs={}
for name in names:
    p=W/name
    assert (p/'receipt.json').is_file(),name
    if name!='wu10_control':
        parity=subprocess.check_output(['python',str(W/'compare_state_reuse.py'),str(W/'wu10_control'),str(p)],text=True)
        (R/(name+'_parity.log')).write_text(parity)
    wall,user,sys=map(float,(R/(name+'.time')).read_text().split())
    checkpoints=[json.loads(x) for x in (R/(name+'.log')).read_text().splitlines() if x.startswith('{"month"')]
    first,last=checkpoints[0],checkpoints[-1];assert first['received']==125 and last['received']==30000
    r=json.loads((p/'receipt.json').read_text())
    runs[name]=dict(elapsed_wall_s=wall,cpu_s=user+sys,whole_qps=30000/wall,engine_elapsed_s=last['elapsed_s'],initial_125_s=first['elapsed_s'],tail_qps=29875/(last['elapsed_s']-first['elapsed_s']),offers=last['offers'],settled_trades=last['closed_trades'],exact_parity=True,observer_schedule=r.get('observer_schedule'),pointer_transport=r.get('pointer_transport'))
    assert last['offers']==267 and last['closed_trades']==41
assert runs['wu10_verify']['observer_schedule']['direct_exact_rows']==runs['wu10_verify']['observer_schedule']['successful_reads']>0
assert runs['wu10_verify']['pointer_transport']['verified_addresses']>0
controls=[runs[n] for n in names[:2]]
gates={}
for name in names[2:4]:
    r=runs[name]
    gates[name]={'whole_beats_both_controls':all(r['whole_qps']>c['whole_qps'] for c in controls),'tail_beats_both_controls':all(r['tail_qps']>c['tail_qps'] for c in controls),'repeated_uninstrumented_candidate':False,'approved':False}
j=dict(work_unit='WU10',approved_runtime='WU08 complete protected foundation; WU09/WU10 optional transport flags off',candidate_approval=False,profile=json.loads((R/'wu10_profile_summary.json').read_text()),runs=runs,gates=gates,exact_comparison=json.loads((W/'wu10_verify'/'parity.json').read_text()),fixture=(R/'wu10_fixture.log').read_text(),scope='Fixed contiguous first 30000 real August Coinexx quotes. Engineering speed and parity only. No model fitting, new trade rules, profit claim, or full-population walk-forward qualification.',rejected_v17_hook='The active method did not match the disk function bytecode at the source identity guard. Original method retained; other exact address transport scopes and V13 original route remain independently exercised.',decisions=['Observer lane snapshots at a single frozen received frontier, never reused across frontiers. Original strict native reads and individual downstream recipients retained.', 'Only original ndarray address extraction is changed for qualified source functions, not floating point, array copies, model math, separate state or timing order.', 'Both candidates off by default: fail strict full-runtime speed qualification; verified but not promoted.'])
(W/'QC_20261218_WU10.json').write_text(json.dumps(j,indent=2)+'\n')
print(json.dumps({k:v for k,v in j.items() if k in ('runs','gates')},indent=2))

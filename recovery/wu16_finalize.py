import json,pathlib,statistics,pstats
W=pathlib.Path('work/lifecycle_population/warm_lifecycle');R=pathlib.Path('recovery')
names=('wu16_control','wu16_verify','wu16_candidate','wu16_candidate_repeat','wu16_control_repeat','wu16_active_control','wu16_active_candidate','wu16_active_candidate_repeat','wu16_active_control_repeat')
runs={}
for name in names:
    p=W/name;t=R/(name+'.time')
    if not (p/'receipt.json').exists() or not t.exists() or not t.read_text().strip():continue
    r=json.loads((p/'receipt.json').read_text());a=list(map(float,t.read_text().split()));l=[json.loads(s) for s in (R/(name+'.log')).read_text().splitlines() if s.startswith('{')]
    exact=name.endswith('_control') or name=='wu16_control' or (p/'parity.json').is_file()
    x=dict(month=r['month'],quotes=r['quotes'],elapsed_wall_s=a[0],cpu_s=sum(a[1:]),whole_qps=r['quotes']/a[0],engine_elapsed_s=l[-1]['elapsed_s'],initial_checkpoint_quotes=l[0]['received'],initial_checkpoint_s=l[0]['elapsed_s'],tail_qps=(r['quotes']-l[0]['received'])/(l[-1]['elapsed_s']-l[0]['elapsed_s']),offers=r['offers'],settled_trades=r['entries'],exact_parity=exact,diagnostic=name=='wu16_verify',resident_hold=r.get('resident_hold'))
    runs[name]=x
controls=['wu16_control','wu16_control_repeat'];candidates=['wu16_candidate','wu16_candidate_repeat']
def gate(cs,ts):
    return all(k in runs for k in cs+ts) and all(runs[t]['exact_parity'] and all(runs[t][metric]>runs[c][metric] for c in cs for metric in ('whole_qps','tail_qps')) for t in ts)
approved=gate(controls,candidates)
active=gate(['wu16_active_control','wu16_active_control_repeat'],['wu16_active_candidate','wu16_active_candidate_repeat'])
fixture=json.loads((R/'wu16_fixture.log').read_text())
native_fixture=json.loads((R/'wu16_native_fixture.log').read_text()) if (R/'wu16_native_fixture.log').exists() else None
p=pstats.Stats(str(R/'wu16_tail.pstats'))
def stats(name):
    return [dict(file=pathlib.Path(k[0]).name,function=k[2],calls=v[1],self_s=v[2],cumulative_s=v[3]) for k,v in p.stats.items() if k[2]==name]
data=dict(work_unit='WU16',protected_parent='WU14',approved_resident_archive=approved,approved_native_projection=active and approved,active_repeat_speed_gate=active,scope='August fixed 30,000 quote engineering comparison; direct source fixtures all nine months and both directions; active April paired repeats if completed. No model fit or order authority change.',runs=runs,fixture=fixture,native_fixture=native_fixture,profile=dict(total_calls=p.total_calls,total_seconds=p.total_tt,source_trace=stats('native_trace'),npz_reads=stats('__getitem__'),capture=stats('capture')),comparison=dict(controls=controls,candidates=candidates,strict_both_metrics_vs_both_controls=True))
# Keep only the relevant NPZ stats, not unrelated __getitem__ calls.
data['profile']['npz_reads']=[x for x in data['profile']['npz_reads'] if x['file']=='_npyio_impl.py']
(W/'QC_20261218_WU16.json').write_text(json.dumps(data,indent=2)+'\n')
print(json.dumps(dict(approved=approved,active=active,runs={k:[round(v['whole_qps'],2),round(v['tail_qps'],2),v['exact_parity']] for k,v in runs.items()},native=native_fixture and native_fixture['counters']),indent=2))

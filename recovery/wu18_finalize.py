import json,pathlib,statistics
W=pathlib.Path('work/lifecycle_population/warm_lifecycle');R=pathlib.Path('recovery')
names=('wu18_control','wu18_verify','wu18_combined','wu18_control_repeat','wu18_combined_repeat','wu18_v16_only','wu18_v16_only_repeat','wu18_witness_only','wu18_witness_only_repeat','wu18_control_final')
runs={}
for name in names:
    p=W/name;t=R/(name+'.time');log=R/(name+'.log')
    if not (p/'receipt.json').is_file() or not t.is_file() or not t.read_text().strip():continue
    r=json.loads((p/'receipt.json').read_text());a=list(map(float,t.read_text().split()));l=[json.loads(s) for s in log.read_text().splitlines() if s.startswith('{')]
    par=p/'parity.json'
    exact=name=='wu18_control' or (par.is_file() and json.loads(par.read_text()).get('trades_exact') is True)
    runs[name]=dict(month=r['month'],quotes=r['quotes'],wall_seconds=a[0],cpu_seconds=sum(a[1:]),whole_qps=r['quotes']/a[0],engine_elapsed_s=l[-1]['elapsed_s'],initial_checkpoint_quotes=l[0]['received'],initial_checkpoint_s=l[0]['elapsed_s'],tail_qps=(r['quotes']-l[0]['received'])/(l[-1]['elapsed_s']-l[0]['elapsed_s']),offers=r['offers'],settled_trades=r['entries'],exact_parity=exact,diagnostic=name=='wu18_verify',v16_state_packet=r.get('v16_state_packet'),bounded_grid_witness=r.get('bounded_grid_witness'))
controls=[n for n in ('wu18_control','wu18_control_repeat','wu18_control_final') if n in runs]
def gate(candidates):
    return len(controls)>=2 and all(runs[b]['exact_parity'] for b in controls) and all(c in runs for c in candidates) and all(runs[c]['exact_parity'] and all(runs[c][metric]>runs[b][metric] for b in controls for metric in ('whole_qps','tail_qps')) for c in candidates)
options={'combined':['wu18_combined','wu18_combined_repeat'],'v16_only':['wu18_v16_only','wu18_v16_only_repeat'],'witness_only':['wu18_witness_only','wu18_witness_only_repeat']}
gates={k:gate(v) for k,v in options.items()}
fixture=json.loads((R/'wu18_v16_fixture.log').read_text())
mature=json.loads((R/'wu18_mature_witness.log').read_text())
data=dict(work_unit='WU18',protected_parent='WU16',approved=gates,runs=runs,v16_fixture=fixture,mature_witness_fixture=mature,restoration=json.loads((R/'wu18_restore_parity.log').read_text()),comparison=dict(controls=controls,options=options,strict_both_metrics_vs_all_matched_controls=True,scope='Protected complete 30,000 chronological April quotes; independent real mature monthly prefix observer fixture and all nine original V16 fold tests. Fixture fill anchors not actual trade decisions.'))
(W/'QC_20261218_WU18.json').write_text(json.dumps(data,indent=2)+'\n')
print(json.dumps(dict(approved=gates,runs={k:[round(v['whole_qps'],2),round(v['tail_qps'],2),v['exact_parity']] for k,v in runs.items()}),indent=2))

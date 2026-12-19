import json,pathlib,hashlib
W=pathlib.Path('work/lifecycle_population/warm_lifecycle');R=pathlib.Path('recovery')
names=('wu19_control','wu19_verify','wu19_candidate','wu19_control_repeat','wu19_candidate_repeat','wu19_transport_only','wu19_transport_only_repeat','wu19_control_final')
runs={}
for name in names:
    p=W/name;t=R/(name+'.time');log=R/(name+'.log')
    if not (p/'receipt.json').is_file() or not t.is_file() or not t.read_text().strip():continue
    r=json.loads((p/'receipt.json').read_text());a=list(map(float,t.read_text().split()));l=[json.loads(s) for s in log.read_text().splitlines() if s.startswith('{')]
    par=p/'parity.json';pr=json.loads(par.read_text()) if par.is_file() else {}
    exact=name=='wu19_control' or (pr.get('trades_exact') is True and pr.get('native_arrays_exact')==17 and pr.get('all_lifecycle_receipts_exact') is True and pr.get('canonical_hft_receipts_exact') is True)
    runs[name]=dict(month=r['month'],quotes=r['quotes'],wall_seconds=a[0],cpu_seconds=sum(a[1:]),whole_qps=r['quotes']/a[0],engine_elapsed_s=l[-1]['elapsed_s'],initial_checkpoint_quotes=l[0]['received'],initial_checkpoint_s=l[0]['elapsed_s'],tail_qps=(r['quotes']-l[0]['received'])/(l[-1]['elapsed_s']-l[0]['elapsed_s']),offers=r['offers'],settled_trades=r['entries'],exact_parity=exact,diagnostic=name=='wu19_verify',dependency_packet=r.get('dependency_packet'),dependency_groups=r.get('dependency_groups'))
controls=[n for n in ('wu19_control','wu19_control_repeat','wu19_control_final') if n in runs]
def gate(candidates):
    return len(controls)>=2 and all(runs[b]['exact_parity'] for b in controls) and all(c in runs for c in candidates) and all(runs[c]['exact_parity'] and all(runs[c][metric]>runs[b][metric] for b in controls for metric in ('whole_qps','tail_qps')) for c in candidates)
options={'combined':['wu19_candidate','wu19_candidate_repeat'],'transport_only':['wu19_transport_only','wu19_transport_only_repeat']}
gates={k:gate(v) for k,v in options.items()}
fixture=json.loads((R/'wu19_dependency_fixture.log').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
restoration={f:{'wu18':sha(W/'wu18_control'/f),'wu19':sha(W/'wu19_control'/f)} for f in ('native_outputs.npz','trades.csv')}
assert all(v['wu18']==v['wu19'] for v in restoration.values())
assert runs['wu19_verify']['exact_parity']
v=runs['wu19_verify']['dependency_packet'];g=runs['wu19_control']['dependency_groups']
for stage in ('19','20','21'):
    assert v['native'][stage]['rows']==g[stage]['rows']==v['stage'][stage]['rows']
    assert v['native'][stage]['packets']==g[stage]['packets']
    assert v['stage'][stage]['direct_output_arrays']==3*g[stage]['rows']
    assert v['stage'][stage]['output_copy_bytes_avoided']==v['native'][stage]['borrowed_output_bytes']
assert v['v21_renewal']['v21_stage_verified']==g['21']['rows']
data=dict(work_unit='WU19',protected_parent='WU16',approved=gates,runs=runs,dependency_fixture=fixture,restoration=restoration,comparison=dict(controls=controls,options=options,strict_both_metrics_vs_all_matched_controls=True,scope='Complete protected 30,000 chronological April quotes. Captured source feature fixture across nine frozen original decision folds; no future information, not trading performance research.'))
(W/'QC_20261218_WU19.json').write_text(json.dumps(data,indent=2)+'\n')
print(json.dumps(dict(approved=gates,runs={k:[round(v['whole_qps'],2),round(v['tail_qps'],2),v['exact_parity']] for k,v in runs.items()}),indent=2))

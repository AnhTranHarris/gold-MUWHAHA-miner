import json,pathlib,pstats
W=pathlib.Path('work/lifecycle_population/warm_lifecycle');R=pathlib.Path('recovery')
names=('wu17_control','wu17_verify','wu17_candidate','wu17_candidate_repeat','wu17_control_repeat','wu17_grid_only','wu17_grid_only_repeat','wu17_grid_control_repeat')
runs={}
for name in names:
    p=W/name;t=R/(name+'.time');log=R/(name+'.log')
    if not (p/'receipt.json').is_file() or not t.is_file() or not t.read_text().strip():continue
    r=json.loads((p/'receipt.json').read_text());a=list(map(float,t.read_text().split()));l=[json.loads(s) for s in log.read_text().splitlines() if s.startswith('{')]
    sp=json.loads((p/'research_spool_receipt.json').read_text())
    exact=name=='wu17_control' or (p/'parity.json').is_file()
    runs[name]=dict(month=r['month'],quotes=r['quotes'],wall_seconds=a[0],cpu_seconds=sum(a[1:]),whole_qps=r['quotes']/a[0],engine_elapsed_s=l[-1]['elapsed_s'],initial_checkpoint_quotes=l[0]['received'],initial_checkpoint_s=l[0]['elapsed_s'],tail_qps=(r['quotes']-l[0]['received'])/(l[-1]['elapsed_s']-l[0]['elapsed_s']),offers=r['offers'],settled_trades=r['entries'],exact_parity=exact,diagnostic=name=='wu17_verify',incremental_grid=r.get('incremental_grid'),research_spool=sp)
def gate(controls,candidates):
    return all(k in runs for k in controls+candidates) and all(runs[t]['exact_parity'] and all(runs[t][metric]>runs[c][metric] for c in controls for metric in ('whole_qps','tail_qps')) for t in candidates)
controls=['wu17_control','wu17_control_repeat','wu17_grid_control_repeat'];candidates=['wu17_candidate','wu17_candidate_repeat']
approved=gate(controls,candidates)
grid_only=gate(controls,['wu17_grid_only','wu17_grid_only_repeat'])
fixture=json.loads((R/'wu17_fixture.log').read_text());menu=json.loads((R/'wu17_menu_fixture.log').read_text())
p=pstats.Stats(str(R/'wu17_tail.pstats'))
profile=[dict(file=pathlib.Path(k[0]).name,fn=k[2],calls=v[1],self_seconds=v[2],cumulative_seconds=v[3]) for k,v in p.stats.items() if k[2] in ('capture','observe','predict') and v[3]>.40]
data=dict(work_unit='WU17',protected_parent='WU16',approved_combined=approved,approved_grid_only=grid_only,scope='Fixed 30,000 chronological real April quotes, complete protected system; exact late-prefix fixtures nine decision months; original menu values reconstructed byte-for-byte while physical schema normalized.',runs=runs,fixture=fixture,menu_fixture=menu,profile=dict(total_calls=p.total_calls,total_seconds=p.total_tt,selected=sorted(profile,key=lambda x:-x['cumulative_seconds'])),comparison=dict(controls=controls,candidates=candidates,grid_candidates=["wu17_grid_only","wu17_grid_only_repeat"],strict_both_metrics_vs_all_matched_controls=True))
(W/'QC_20261218_WU17.json').write_text(json.dumps(data,indent=2)+'\n')
print(json.dumps(dict(approved_combined=approved,approved_grid_only=grid_only,runs={k:[round(v['whole_qps'],2),round(v['tail_qps'],2),v['exact_parity'],v['research_spool']['bytes']] for k,v in runs.items()}),indent=2))

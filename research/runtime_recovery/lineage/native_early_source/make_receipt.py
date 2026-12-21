import json,hashlib,re,shutil
from pathlib import Path
from compare_outputs import compare
b=Path('candidate');logs=b/'receipts/native_early_source';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
names=['base90','base60','basegap','early90','final90','final60','finalgap','sealed90','sealed60','sealedgap','sealedcheck90','sealedcheck60','sealedcheckgap','sealedprofile90']
runs={};comparisons={}
for name in names:
 p=Path(name)/'lineage/native_source_graph'
 src=json.loads((p/f'{name}.source.json').read_text());o=json.loads((p/f'{name}.owner.json').read_text());m=json.loads((p/f'{name}.json').read_text())
 log=Path(name+'.log');s=log.read_text()
 v1=re.search(r'EARLY_V1 (.+)',s);packet=re.search(r'NATIVE_EARLY_SOURCE_RECEIPT (.+)',s);rec=re.search(r'SOURCE_RECORDS (.+)',s);auth=re.search(r'EXECUTION_AUTHORIZATION (.+)',s)
 stage={k:{'calls':int(c),'seconds':int(t)/1e9} for k,c,t in re.findall(r'UPSTREAM_PROFILE (\S+) calls=(\d+) ns=(\d+)',s)}
 runs[name]={'quote_count':src['quotes'],'chunk':src['chunk'],'e2e_qps':src['quotes']/src['wall_s'],'wall_s':src['wall_s'],'advance_s':src['advance_s'],'owner_step_s':o['native_owner_step_s'],'source_offers':src['offers'],'fills':m['entries'],'settlements':m['settled'],'candidates':m['candidates'],'issued':m['issued'],'end_balance_cents':m['end_balance_cents'],'observer_fills':src['paired']['observer_fills'],'observer_settled':src['paired']['observer_settled'],'authorization':json.loads(auth[1]),'timed_stages':stage,'v1':{k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',v1[1])} if v1 else {},'early_native':json.loads(packet[1]) if packet else {},'records':{k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',rec[1])} if rec else {},'log_sha256':sha(log)}
 shutil.copy2(log,logs/log.name)
 if name.startswith('sealed') or name=='early90' or name.startswith('final'):
  ref='base90' if name.endswith('90') else 'base60' if name.endswith('60') else 'basegap'
  comparisons[name]=compare(ref,name)
# Final normal and packet diagnostic execution comparisons (excluding prototype and intermediate)
final=[n for n in names if n.startswith('sealed')]
qcnames=['sealedcheck90','sealedcheck60','sealedcheckgap']
checks={k:sum(runs[n]['early_native']['reference'][k]['fields'] for n in qcnames) for k in ['v4_cb','ev_cb']}
gates={k:sum(runs[n]['early_native']['reference'][k]['discrete'] for n in qcnames) for k in checks}
maxdiff={k:max(runs[n]['early_native']['reference'][k]['max_abs'] for n in qcnames) for k in checks}
baseline_files={n:{p.name:sha(p) for p in (Path(n)/'lineage/native_source_graph').glob(n+'.*') if p.suffix!='.json'} for n in ['base90','base60','basegap']}
receipts={'parent_commit':'8d638e0de0efd306a2d38ef22286fe644bf3dbdb','audit_commit':'a0a230bbc373f7846e589a14b74b19341a8fede7','parent_archive_sha256':sha(Path('parent.zip')),'status':'research_candidate_throughput_gate_unmet','distinct_authentic_quotes':158000,'scopes':{'primary':{'offset':5015135,'n':90000},'separate':{'offset':6000000,'n':60000},'gap':{'offset':4959006,'n':8000}},'runs':runs,'output_comparisons':comparisons,'final_native_output_comparisons':{'runs':final,'matched':sum(sum(comparisons[n].values()) for n in final),'total':sum(len(comparisons[n]) for n in final)},'v1_removal':{'historical_quote_visits_prior_audit':49371018,'older_than_1h_prior_audit':20542837,'normal_history_callback_bind':False,'obsolete_read_api':'fail_closed','frame_bytes_prior':59128,'frame_bytes_current':56728,'unit_oracle_exact_fields':17313,'unit_grade_exact_fields':65670,'exact_oracle_replay_fields':sum(runs[n]['v1']['oracle_checks']*29 for n in qcnames),'exact_grade_replay_fields':sum(runs[n]['v1']['grade_checks']*11 for n in qcnames)},'v4_v11_qc':{'compared_fields':checks,'exact_discrete_gates':gates,'max_abs':maxdiff},'primary_avoided':{'v4_duplicate_head_evals':55624,'v11_duplicate_mode_projections':9012,'v11_python_tree_fallbacks':15771,'history_calls':696},'next_broad_4h_buffer':{'code':'lineage/reciprocal/inherited_r123.hpp R123Geometry, consumed by DataPlane','retention_ms':14400000,'estimated_peak_nodes':57753,'estimated_peak_older_than_1h_nodes':43470,'nominal_node_payload_bytes':5544288,'note':'derived from actual tape timestamps and nominal 96-byte Node, not measured RSS or allocation; specialized feature consumers require redesign'},'baseline_artifact_sha256':baseline_files,'source_generator_exact':True,'binary_hashes':{'source':sha(b/'candidate/engine_aovl_historical_independence.so'),'native_early_owner':sha(b/'lineage/native_early_source/owner.so')},'limitations':['not full population','not independent walk-forward','not MT5','not 30k QPS','existing 4h broad market geometry still active','remaining finite adaptive and delayed authorizations','numerical continuous fields not universally bit-exact; tested discrete gates and connected outputs exact','primary and separate actual net negative unchanged']}
(b/'receipts/native_early_source_receipt.json').write_text(json.dumps(receipts,indent=2)+'\n')
shutil.copy2('v1_unit.log',logs/'v1_unit.log')
print('FINAL QC',receipts['final_native_output_comparisons'],'field checks',checks,'gates',gates,'maxdiff',maxdiff)
print('timing',[(n,round(runs[n]['e2e_qps'],2)) for n in ['base90','early90','sealed90','sealedprofile90','base60','sealed60','basegap','sealedgap']])

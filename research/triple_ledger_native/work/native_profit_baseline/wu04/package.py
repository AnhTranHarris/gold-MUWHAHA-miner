"""WU04 additive delta. All data below are original received population evidence;
engineering parity is stored separately and never counted as population."""
from pathlib import Path
import hashlib,zipfile,json,sys
D=Path(__file__).resolve().parent.parent;root=D.parent.parent;W=D/'wu04'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
old=root/'TL_NATIVE_PROFIT_BASELINE_ACCELERATION_WU03_20261216.zip'
assert sha(old)=='d6159efa7c3ae2cdd0aff88327a58560dd7a924c95bc23cfea9ab9397712e3cc'
pins=json.loads((D/'nine_month_tapes.json').read_text())
paths=[D/'run_wu04.py',D/'run_campaign_wu04.py',D/'verified_progress.json']
monthly={};previous=0
with zipfile.ZipFile(old) as z:
 for m,log in [(1,'january'),(2,'february'),(6,'june')]:
  n=pins[str(m)]['quotes'];folder=D/f'm{m:02}_{n}_profit-baseline_4.0_fast';j=folder/'received';prefix=str(j.relative_to(root))+'/'
  r=json.loads((j/'progress.json').read_text());c=json.loads((j/'checkpoint.json').read_text());mfest=json.loads((j/'shards.json').read_text())
  assert c['progress']==r and c['manifest']==mfest and c['maturity_sha256']==sha(j/'maturity.bin') and c['maturity_bytes']==(j/'maturity.bin').stat().st_size
  assert r['required']==n and mfest['identity']['quote_sha256']==pins[str(m)]['sha256']
  oldshards=0;prior=0
  if m==1:
   prior=json.loads(z.read(prefix+'progress.json'))['received'];om=json.loads(z.read(prefix+'shards.json'));oldshards=len(om['shards']);assert mfest['shards'][:oldshards]==om['shards']
   for e in om['shards']:assert (j/e['name']).read_bytes()==z.read(prefix+e['name'])
   b=z.read(prefix+'maturity.bin');assert (j/'maturity.bin').read_bytes()[:len(b)]==b
  previous+=prior
  paths+=[j/'maturity.bin',j/'checkpoint.json',j/'progress.json',j/'shards.json']+[j/e['name'] for e in mfest['shards'][oldshards:]]
  monthly[m]=dict(r,prior_received=prior,new_quotes=r['received']-prior,previous_shards_in_parent=oldshards,r5_vector_in_population=m==6)
  assert r['received']>=prior
  # Actual main process stopped gracefully; every local committed shard validated separately.
  assert 'PARTIAL WORK UNIT' in (W/f'{log}.log').read_text()
for m in range(1,10):
 if m not in monthly:monthly[m]=dict(received=0,required=pins[str(m)]['quotes'],offers=0,maturity_records=0,all_quotes_received=False,complete=False,prior_received=0,new_quotes=0)
total=sum(x['received'] for x in monthly.values());target=sum(x['required'] for x in monthly.values());complete=sum(x['complete'] for x in monthly.values())
r5=json.loads((W/'r5_benchmark.json').read_text());assert len(r5)==9
r=dict(parent_drive_id='1vEjswK6jwaG8PPgmXhV5jikk7WAM2XNG',parent_sha256=sha(old),current_quotes=total,prior_quotes=previous,new_quotes=total-previous,required_quotes=target,completed_months=complete,monthly=monthly,profit_weight=4.0,loss_decision_authority=0,original_admission_fixed=True,new_fit=False,downstream_changes=False,prior_prefix_exact=True,checkpoint_exact=True,r5_engineering_comparisons=sum(v['comparisons'] for v in r5),r5_engineering_values=sum(v['feature_values'] for v in r5))
(W/'receipt.json').write_text(json.dumps(r,indent=2)+'\n')
(W/'README.md').write_text(f"""# Native Profit Baseline — WU04
Additive delta over WU03 Drive {r['parent_drive_id']}, SHA256 {r['parent_sha256']}. Apply WU04 over WU03, WU02 and WU01 with all original pinned quote tapes and runtime dependencies. The inherited WU03 January offer shards are not duplicated; the new manifest references the original immutable shards plus WU04 extensions.

## Actual population acquisition (not a sample)
{total:,} / {target:,} original Coinexx quotes committed across January, February and June, {total-previous:,} newly acquired. The native monthly initialization and chronological received-tick processing are unchanged. January replay verified the complete WU03 prefix before extension. February was safely stopped in response to resource pressure. June used the additional R5 vectorized accelerator. All three executed the WU03 native R1/R2/R4/V5 acceleration and inherited WU02 V9/V17 streaming. Maximum Profit weight 4.0; Maximum Loss had zero entry decision authority, original admission unchanged. No downstream changes, no model fit, no WhatIf V5 + R03 grade, no completed month. Actual results and the three checkpoint journals are authoritative.

## R5 original formulas
Vectorized the 8/12-scale features, asymmetric side terms, ordered quote event paths and original frozen basis, preserving all R5A/B/C/D/E outputs, original coefficients and separate side logic. {r['r5_engineering_comparisons']:,} callback comparisons and {r['r5_engineering_values']:,} feature values matched exactly in engineering prefix witnesses spanning all nine months (4.5M consecutive source quotes processed by the feature scanner, NOT trading population). Isolated speedup varies by month and compilation/warm-up, see r5_benchmark.json. Native February comparison matched 1,192 formula calls, every terminal array (18), every full offer evidence channel (17) and maturity bytes. This is not a profitability or accuracy grade.

## Full-population execution infrastructure
The new run_campaign_wu04.py enables all WU03 and WU04 accelerators for all months. Sustained execution by default, with a global stop/pause/resume control file, per-month immutable checkpoints and independent per-month process scheduling. The original monthly cold starts are independent; cross-month continuous transfer is not implemented. Resource headroom guard stops processes at safe commits; it cannot guarantee survival of a sudden allocation failure. Native file-backed allocator already exists in inherited engine, made available with --spool-dir. Exact February native witness matched all terminal and evidence outputs with a 1 MiB spool threshold. Full-month RAM/disk use not qualified. Current host limits and increasing retained native history prevent a promise of completing the entire 71.8M population in one chat; no hidden suppression of intelligence. A larger Linux or WSL2 machine with ample RAM/storage and sustained runtime is an available execution route, provided the original pinned dependencies/quote tapes are restored. No native heap persistence; use resident pause/resume to avoid replay when process stays alive.

Commands (Linux):
    python work/native_profit_baseline/run_campaign_wu04.py --plan
    python work/native_profit_baseline/run_campaign_wu04.py --parallel 1 --spool-dir /path/to/large/local/disk
To pause, write 'pause' to work/native_profit_baseline/wu04/resident/campaign.control; 'run' to resume; 'stop' for controlled termination. Use --work-unit-seconds to bound an entire supervisor invocation, otherwise no time limit. Use --min-free-gib and --min-disk-gib to reserve resource headroom. All 9 complete receipts must exist before official full teacher grading. Do not activate Maximum Loss automatically.

Evidence and native state: transaction journals remain local or can be restored from Drive deltas; out-of-fit causal feature/teacher boundary unchanged. Native state cannot yet be restored directly from disk spool or quote checkpoints. Restart still reconstructs the full received prefix from original quotes.
""")
paths+=sorted(p for p in W.iterdir() if p.is_file() and p.suffix in ('.py','.log','.json','.md'))
for key in ('native_parity.json','spool_parity.json'):
 a=D/json.loads((W/key).read_text())['candidate']
 paths+=[a/'receipt.json',a/'native.npz']+sorted(f for f in (a/'received').iterdir() if f.is_file() and not f.name.endswith('.pending'))
paths=list(dict.fromkeys(paths))
archive=root/'TL_NATIVE_PROFIT_BASELINE_ACCELERATION_WU04_20261216.zip'
manifest=''.join(f'{sha(f)}  {f.relative_to(root)}\n' for f in paths)
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
 for f in paths:z.write(f,str(f.relative_to(root)))
 z.writestr('WU04_MANIFEST.sha256',manifest)
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
print(json.dumps(dict(archive=str(archive),size=archive.stat().st_size,sha256=sha(archive),files=len(paths),receipt=r),indent=2))

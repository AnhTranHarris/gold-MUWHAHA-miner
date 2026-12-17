"""Seal the bounded WU03 work unit; require intact WU02 prefix and qualified combined outputs."""
from pathlib import Path
import hashlib,zipfile,json,sys,numpy as np
D=Path(__file__).resolve().parent.parent;root=D.parent.parent;W=D/'wu03'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
old=root/'TL_NATIVE_PROFIT_BASELINE_ACCELERATION_WU02_20261216.zip'
assert sha(old)=='6807e4586a1e53085cb9e036e5551136d405c50e96d6f7bdaf83cd96e869234e'
j=D/'m01_7699274_profit-baseline_4.0_fast/received';r=json.loads((j/'progress.json').read_text());c=json.loads((j/'checkpoint.json').read_text());m=json.loads((j/'shards.json').read_text())
assert c['progress']==r and c['manifest']==m and c['maturity_sha256']==sha(j/'maturity.bin') and c['maturity_bytes']==(j/'maturity.bin').stat().st_size
prefix=str(j.relative_to(root))+'/'
with zipfile.ZipFile(old) as z:
 prior=json.loads(z.read(prefix+'progress.json'))
 om=json.loads(z.read(prefix+'shards.json'))
 assert m['shards'][:len(om['shards'])]==om['shards']
 for e in om['shards']:assert (j/e['name']).read_bytes()==z.read(prefix+e['name'])
 b=z.read(prefix+'maturity.bin');assert (j/'maturity.bin').read_bytes()[:len(b)]==b
assert r['received']>prior['received']
q=sum(x['quotes'] for x in json.loads((D/'nine_month_tapes.json').read_text()).values())
p=json.loads((W/'native_parity.json').read_text());assert len(p)==4 and all(x['exact'] for x in p)
rec=dict(parent_drive_id='1vKErtKVVr6xm__Mfo3T1ZVlLhvJbp--I',parent_sha256=sha(old),prior=prior,current=r,delta={k:r[k]-prior[k] for k in ('received','offers','maturity_records')},population_quotes=q,month_count_complete=0,profit_weight=4.0,loss_decision_authority=0,original_admission_fixed=True,new_fit=False,downstream_changes=False,prior_prefix_exact=True,checkpoint_exact=True,new_accelerators_used_for_population=False,combined_qualification=p[-1])
(W/'receipt.json').write_text(json.dumps(rec,indent=2)+'\n')
(W/'README.md').write_text(f"""# Native Profit Baseline — WU03 (2026-12-16)
Additive delta over WU02 Drive {rec['parent_drive_id']} SHA256 {rec['parent_sha256']}. Original native runtime, all WU01 base dependencies and nine pinned Coinexx tapes remain prerequisites. No changes to inherited directional heads or entry admission, the 4.0 Maximum Profit experimental weight, or Maximum Loss zero decision authority; no downstream changes.

## Native acquisition
January extended from {prior['received']:,} to {r['received']:,} consecutive received quotes of {r['required']:,}; {r['offers']:,} native entry offers, {r['maturity_records']:,} strictly released maturity records. WU02 immutable shard bytes and maturity prefix preserved exactly; current atomic commit and maturity SHA256 verified. This was the full-month acquisition target, interrupted at a controlled work-unit boundary. No samples substituted, no fitting, no profitability or WhatIf V5 + R03 grade. Remaining population: {q-r['received']:,} quotes across the incomplete nine-month campaign. Actual run used WU02 V17/V9/rolling history. New WU03 accelerators were qualified independently while it ran; not yet used for this acquired population.

## Acceleration
* R2: persistent C++ quote scanner keeps all original 228 geometry outputs, 12 lookbacks, direction-change state, independent clock-probe maturity and original 30s horizon. 115,596 exact outputs on three engineering prefixes totalling 1.5M real quotes; 136.1x–158.4x isolated scanner acceleration, not total runtime. Bounded rolling prefix, range extents and mature memory; backwards request falls back to original.
* R1: same exact first 128 original features, separate original heads and original label formulas; pointer view avoids copying entire quote tape for each label. September 131/131 feature and 543/543 label callbacks exact.
* R4: original side-specific analog and horizon sufficient statistics retained instead of repeated full memory traversals; 298/298 February, 583/583 September callbacks exact. 450 newly matured rows vs 147,076 original input-row traversals in September.
* V5: original global adaptive and local residual memory, original static feature/weight logic, speculative current-row calculation isolated; 298/298 February and 583/583 September global/local/static callbacks exact. Source prefix checked before reusing learned state.
* Combined R1/R2/R4/V5 September test: all 18 terminal arrays, 17 full per-offer evidence channels and exact maturity bytes matched WU02. These are engineering comparisons only. R2 582 exact and one original fallback; 131 offers, 92 entries and 24 side switches unchanged; 131 eligible Maximum Loss forecasts, zero decision authority.

## Resume
Apply over WU02. On Linux x86-64:
    python work/native_profit_baseline/wu03/build_r2.py
    g++ -O3 -std=c++17 -fPIC -shared work/native_profit_baseline/wu03/r2_stream.cpp -o work/native_profit_baseline/wu03/r2_stream.so
    python work/native_profit_baseline/verify_saved.py
    python work/native_profit_baseline/run_campaign_wu03.py --profit-weight 4.0
All four additionally qualified accelerators enabled alongside WU02. Campaign stops on incomplete month; full-only grading after all months complete. Optional --work-unit-seconds or --control-file as WU02. Native heap still not portable; restart must replay exact prefix. Monthly cold starts still independent; continuous cross-month native state and performance comparison remain unfinished. No automatic loss authority reactivation. Engineering proof output paths included. No claim of walk-forward survivability until eventual actual forward demo.
""")
paths=[D/'run_wu03.py',D/'run_campaign_wu03.py',D/'verified_progress.json']
paths+=sorted(p for p in W.iterdir() if p.is_file() and p.suffix in ('.py','.cpp','.so','.log','.json','.txt','.md','.sha256'))
paths+=[j/'maturity.bin',j/'checkpoint.json',j/'progress.json',j/'shards.json']+[j/e['name'] for e in m['shards']]
for t in p:
 a=D/t['candidate']
 paths+=[a/'receipt.json',a/'native.npz']+sorted(f for f in (a/'received').iterdir() if f.is_file() and not f.name.endswith('.pending'))
paths=list(dict.fromkeys(paths))
archive=root/'TL_NATIVE_PROFIT_BASELINE_ACCELERATION_WU03_20261216.zip'
manifest=''.join(f'{sha(f)}  {f.relative_to(root)}\n' for f in paths)
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
 for f in paths:z.write(f,str(f.relative_to(root)))
 z.writestr('WU03_MANIFEST.sha256',manifest)
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
print(json.dumps(dict(archive=str(archive),size=archive.stat().st_size,sha256=sha(archive),files=len(paths),receipt=rec),indent=2))

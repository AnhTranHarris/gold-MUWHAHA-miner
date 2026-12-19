import json,pathlib
W=pathlib.Path('work/lifecycle_population/warm_lifecycle')
q=json.loads((W/'QC_20261218_WU19.json').read_text())
f=q['dependency_fixture'];v=q['runs']['wu19_verify']['dependency_packet'];g=q['approved']
chosen='combined' if g['combined'] else 'transport_only' if g['transport_only'] else None
status='WU19 '+chosen if chosen else 'WU16 unchanged'
lines=[f"""# WU19 — native V19/V20/V21 dependency delivery

Protected parent WU16. WU17 and WU18 research options remain disabled. **Approved complete-engine runtime: {status}.** No change to original directional, ledger, lifecycle, account, or adaptive owner rules. No predictive cache shared across specialists or across events. No change to rolling 120-second market lookback, entry/hold/exit decision ordering, thresholds, frozen model weights, source features or training.

## Transport architecture

The existing grouped receiver already prepares the shared market geometry natively. WU19 removes repeated ctypes row decoding by using a synchronous C++ CPython/NumPy ABI adapter, with read-only borrowed input views and three writable receiver-owned output views. The original independent stage owners run once per row in the original order. No callback or view is kept across the native receiver boundary. The existing qualified direct V19/V20 kernels are limited to active grouped destinations; V21 uses independent immutable renewal tables, original per-origin adaptive state, and native output destinations. Original allocated paths retained for disabled mode.

| Stage | Packets | Ordered specialist rows | Direct destination arrays | Logical output copy bytes avoided |
|---|---:|---:|---:|---:|"""]
for s in ('19','20','21'):
    a=v['native'][s];b=v['stage'][s]
    lines.append(f"| V{s} | {a['packets']:,} | {a['rows']:,} | {b['direct_output_arrays']:,} | {b['output_copy_bytes_avoided']:,} |")
a=v['checks'];m=v['v21_renewal'];k=v['direct_kernel'];total=sum(b['output_copy_bytes_avoided'] for b in v['stage'].values())
lines.append(f"""
Real protected April diagnostic: {total:,} logical output-copy bytes removed, not peak RSS or GPU memory. {a['original_views_exact']:,} original input views / {a['original_view_coordinates_exact']:,} original coordinates compared exactly. Direct owner kernel deliveries V19 {k['v19_direct']:,}, V20 {k['v20_direct']:,}; {m['v21_stage_verified']:,} independent V21 stage reference checks, {m['v21_renewal_verified']:,} renewal comparisons, {m['v21_mix_verified']:,} mixture comparisons, {m['v21_center_norm_rows_reused']:,} immutable centroid norm rows reused.

All nine fold fixture: {sum(f['rows'].values()):,} specialist rows, {f['coordinates_exact']:,} output coordinates exactly equal; causal per-origin state and owner order checked. Median isolated fixture speedup {f['median_speedup']:.3f}x over alternating matched pairs. Fixture is not the whole runtime.

## Protected throughput and output gate

30,000 chronological real April quotes, full connected engine, initial simulated capital $100,000, fixed 0.01 lot and one open position. Identical control native output archive and trades CSV to restored WU18 control. Fresh separate full comparators include 17 native arrays, exact settled trades, menu evidence, bounded export, research and account paths, lifecycle receipts and canonical HFT receipts. No training or real-money performance claims.

| Run | Whole quotes/sec | Warm tail quotes/sec | Exact |
|---|---:|---:|---|""")
for n,r in q['runs'].items():lines.append(f"| {n} | {r['whole_qps']:.2f} | {r['tail_qps']:.2f} | {r['exact_parity']} |")
lines.append(f"""
Strict gate: combined {g['combined']}; transport-only {g['transport_only']}. Two timed candidates must both outperform every matched control on both whole and warm-tail measures, in addition to complete output parity. Instrumented diagnostic excluded. Unqualified candidate is kept opt-in, never silently enabled. This engineering prefix does not establish full population runtime, profitability, or walk-forward survivability.

## Restoration and test commands

- Build: `g++ -O3 -std=c++17 -fno-fast-math -ffp-contract=off -shared -fPIC -I"$(python -c 'import sysconfig;print(sysconfig.get_paths()["include"])')" -I"$(python -c 'import numpy;print(numpy.get_include())')" work/lifecycle_population/warm_lifecycle/dependency_packet.cpp -o work/lifecycle_population/warm_lifecycle/_dependency_packet.so`.
- Fixture: `python work/lifecycle_population/warm_lifecycle/test_dependency_packet.py`.
- Optional candidate: `bash recovery/run_candidate_wu19.sh --month 4 --engineering-prefix 30000 --out <new-dir>`. Set TL_DEP_V21_RENEWAL=0 to isolate transport; TL_DEP_PACKET_VERIFY=1 for original-view/reference checks. For protected rollback, clear WU19 flags and use original WU16 launcher.
- Overlay WU19 over verified WU16, WU17, and WU18 archives, in that order. No source tick tape duplication. Reconstruct identical native NPZ aliases using the WU19 restore script. Full research SQLite files are not duplicated; original benchmark artifacts and comparator receipts retained.
""")
(W/'README_WU19.md').write_text('\n'.join(lines)+'\n')
if chosen:
    r=pathlib.Path('recovery/run_approved_wu19.sh')
    r.write_text('#!/bin/bash\n# Qualified WU19 exact flags over WU16.\nset -euo pipefail\ncd "$(dirname "$0")/.."\nexport TL_DEP_V21_RENEWAL='+str(int(chosen=='combined'))+' TL_DEP_DESTINATION=1 TL_DEP_PACKET_VERIFY=0\nexec bash recovery/run_candidate_wu19.sh "$@"\n');r.chmod(0o755)

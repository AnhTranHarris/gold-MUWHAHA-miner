import json,pathlib
W=pathlib.Path('work/lifecycle_population/warm_lifecycle')
q=json.loads((W/'QC_20261218_WU17.json').read_text())
a=q['fixture']['aggregate'];v=q['runs']['wu17_verify']['incremental_grid'];c=q['runs']['wu17_control']['research_spool'];s=q['runs']['wu17_candidate']['research_spool']
f=q['fixture']['folds'];t=sum(x['full_prefix_witness_seconds'] for x in f);u=sum(x['bounded_witness_seconds'] for x in f)
m=q['menu_fixture'];approved=q['approved_combined'] or q['approved_grid_only'];config='WU17 combined' if q['approved_combined'] else 'WU17 grid-only' if q['approved_grid_only'] else 'WU16 unchanged'
lines=[f"""# WU17 — exact downstream trajectory and independent witness reuse; report-only menu normalization

Protected parent: WU16. No trade authority, ledger, specialist, model weights, BUY/SELL separation, original mathematical feature, lookback, accounting, learning rule or 120-second operational ledger scope was removed. WU17 does not add any future quote access; it is computational engineering, not fitting. **Approved execution: {config}.**

## Native H06R4A/B trajectory and independent witness

Original observer reconstructs its trajectory from the original fill on every observation. The incremental C++ owner (trade, direction) advances the original natural event clock, retains prior event features, treats forced endpoints as ephemeral, and retires expired states. Original grid feature arithmetic and output layout are preserved. The independent witness still uses the original grid builder, given the exact received causal slice starting at the earliest required predecessor/completed observed bars across all four original bar windows. It is independent of the incremental state.

- Nine original real-tick decision months, both sides, three frontiers per fold: 864 original grid outputs, 54 independent full-prefix witness comparisons, and all recorded fixture surface forecasts exact (96). Witness rows reconstructed: {a['original_prefix_quote_records_reconstructed']:,} -> {a['bounded_prefix_quote_records_reconstructed']:,}; ({a['witness_quote_records_avoided']:,} fewer, {100*a['witness_quote_records_avoided']/a['original_prefix_quote_records_reconstructed']:.4f}% reduction); isolated witness wall time {t:.6f}s -> {u:.6f}s ({t/u:.1f}x). This counts logical quote records in reconstruction, **not bytes of physical copies, cross-host speed or complete-system throughput**.
- Complete protected April engineering run: {v['observed_grid_exact']:,} directly compared grid events; {v['witness_full_prefix_exact']} independent full-prefix witnesses exact; trajectory quote visits {v['original_quote_visits']:,} -> {v['quote_visits']:,}; feature emissions {v['original_features_emitted']:,} -> {v['features_emitted']:,}. Peak {v['peak_states']} resident grid states, {v['expired_states']} retired, max observed age {v['maximum_age_ms']} ms.
- Original H06R4D single-event surface invocation skips only the five empty group scans per valid single-event request, retaining separate products, weights and original math. Full diagnostic {v['surface_prediction_exact']:,} byte-identical predictions / {v['surface_empty_group_scans_avoided']:,} empty scans avoided. Other shapes use original predictor.

## Report-only immutable menu payload sharing

HFT7/HFT9/PLERCI record payloads are keyed by exact dtype/shape/bytes, separately from each recipient metadata/identity. A bounded frontier-local cache and SHA-256 checked normalized disk table store arrays once; every original tuple is reconstructed by the reader regardless of whether the flag is enabled. Invalid layouts keep their original path. No forecast input or learner is relying on this normalized table.

- Menu-only real-record fixture: {m[0]['exact_original_rows']:,} original encoded records recovered byte-for-byte; {m[1]['receipt']['shared_menu_payloads']['unique_payloads']:,} unique payloads, database {m[0]['receipt']['bytes']:,} -> {m[1]['receipt']['bytes']:,} bytes ({100*(1-m[1]['receipt']['bytes']/m[0]['receipt']['bytes']):.2f}% reduction).
- Full April spool: {c['bytes']:,} -> {s['bytes']:,} bytes ({100*(1-s['bytes']/c['bytes']):.2f}% reduction). Physical schema intentionally differs; reconstructed original menu rows, all other evidence and all outputs match. No raw tick data copied.
- Full diagnostic/output parity: 736 offers, 27 settled trades, all 17 native output arrays, 4,020 menu fields, 76 early fields, 66,358 research evidence records, 567 shared lane packets, 203 frontiers, 2,673 account-path records, complete inherited lifecycle and canonical HFT receipts exact.

## Same-host protected engineering benchmark

Each run uses the same chronological 30,000 April Coinexx quotes and full WU16 protected settings. Whole speed includes initialization; tail starts at the fixed first checkpoint. The instrumented original-reference run is excluded from promotion decisions.

| Run | Whole quotes/sec | Tail quotes/sec | Exact |
|---|---:|---:|---|
"""]
for n,r in q['runs'].items():lines.append(f"| {n} | {r['whole_qps']:.2f} | {r['tail_qps']:.2f} | {r['exact_parity']} |")
lines.append(f"""
Strict two-candidate / all matching controls gate for whole and tail speed: combined **{q['approved_combined']}**, grid-only **{q['approved_grid_only']}**. No promotion based solely on isolated microbenchmarks. Neither the fixture nor the 30k engineering benchmark is a full-month performance report, walk-forward profitability or live-demo qualification.

## Next measured priority

The protected tail profile still attributes 2.079 instrumented seconds to 733 V16 static calls, 3.255 seconds to dependency-group batch handling, and 4.142 seconds to 202 observer captures. V16 repeats source-equivalent state feature preparation across its two schedule modes; investigate exact shared feature inputs, distinct policy/head evaluation, and original callback ordering rather than merging independent outputs. Time the bounded witness in a genuinely mature causal run before promoting it separately.

## Reproduction and recovery

- Build: `python work/lifecycle_population/warm_lifecycle/build_incremental_grid.py`.
- WU16 control: `bash recovery/run_approved_wu16.sh --month 4 --engineering-prefix 30000 --out <new-dir>` with both WU17 flags clear.
- Candidate: `bash recovery/run_candidate_wu17.sh --month 4 --engineering-prefix 30000 --out <new-dir>`. Set `TL_MENU_PAYLOAD_REUSE=0` to isolate grid, `TL_GRID_VERIFY=1` to compare original reference each event, `TL_GRID_INCREMENTAL=0` to isolate report storage.
- Recovery: WU16 fast restore + compact WU17 overlay, pinned base source/tapes; complete receipts included (not full SQLite databases). Identical native NPZ files are stored once; `python recovery/wu17_restore_evidence.py` reconstructs every named alias from the verified canonical output if desired. Full spool values can be reproduced using the comparator. Rollback: WU16 original launcher / flags clear.
""")
(W/'README_WU17.md').write_text('\n'.join(lines)+'\n')
if approved:
    r=pathlib.Path('recovery/run_approved_wu17.sh')
    r.write_text('#!/bin/bash\n# Qualified WU17 flags over unchanged WU16.\nset -euo pipefail\ncd "$(dirname "$0")/.."\nexport TL_GRID_INCREMENTAL=1 TL_GRID_VERIFY=0 TL_MENU_PAYLOAD_REUSE='+('1' if q['approved_combined'] else '0')+'\nexec bash recovery/run_approved_wu16.sh "$@"\n');r.chmod(0o755)

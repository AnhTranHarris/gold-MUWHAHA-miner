import json,pathlib
W=pathlib.Path('work/lifecycle_population/warm_lifecycle')
q=json.loads((W/'QC_20261218_WU18.json').read_text())
a=q['v16_fixture'];v=q['runs']['wu18_verify']['v16_state_packet'];w=q['runs']['wu18_verify']['bounded_grid_witness'];m=q['mature_witness_fixture']['summary']
g=q['approved'];chosen='combined' if g['combined'] else 'v16_only' if g['v16_only'] else 'witness_only' if g['witness_only'] else None
status='WU18 '+chosen if chosen else 'WU16 unchanged'
lines=[f"""# WU18 — isolated V16 shared state packets / same-tree batch and mature independent witness

Protected parent: WU16. WU17 trajectory and storage candidates remain disabled. **Approved complete-engine execution: {status}.** No change to training, weights, thresholds, trade authority, feature definitions, native nine-source ownership, historical frozen mask representation, BUY/SELL or Actual/Maximum Profit/Maximum Loss identity, original downstream mechanisms, or 120-second operational ledger scope. All data remains causal.

## 1. V16 exact schedule-independent state preparation

WU09 already contained an exact V16 singleton packet within an unpromoted multi-component bundle. WU18 isolates the V16 work, extends it to a bounded 1–64-row native packet, and independently batches same-model tree rows. Source and feature source hashes are checked; original frozen mask conversion remains intact.

- Generate each separate directional basis using its unchanged original code. Native C++ emits all 14 original state matrices once, in their original dtype and coordinate order. Both schedule modes consume the same immutable per-call inputs; no cached output, model weights, or state crosses a call. Maximum allocation 1,139,712 bytes; unsupported batch sizes and unusual signatures use original static.
- Side/schedule-specific Actual and virtual clipping coefficients are still computed separately but reused across seven states. Original summation order remains intact.
- For each side and schedule, the existing frozen tree receives the 7 original state row groups as one batch; distinct trees, state row outputs, and all weights stay separate. All nonempty economic and policy products retain the original arithmetic. Only truly empty economic row selections avoid a zero-length matrix product; original zero output stays unchanged.
- Fixture: {a['exact_events']} exercised calls across all nine decision folds (all eligible calls directly compared, 65-row paths use unchanged original static), 1–65-row shapes, signed-zero, all valid mask forms, no invalid-union bypass, independent output ownership. {a['diagnostic']['static_fields_exact']:,} optimized static coordinates and {a['diagnostic']['state_coordinates_exact']:,} feature coordinates directly compared byte-for-byte. {a['diagnostic']['tree_scores_exact']:,} tree scores individually reference-checked; median complete V16 static throughput improvement **{a['median_speedup']:.2f}x** over four alternating 405-call timing pairs. Synthetic fixture inputs test numerical boundaries; not historical trading results.

Protected April diagnostic, actual engine calls:
- {v['static_calls']:,} static calls / {v['static_fields_exact']:,} original outputs byte-identical.
- {v['original_state_matrix_builds']:,} -> {v['native_state_matrix_builds']:,} state matrices; {v['duplicate_state_coordinates_avoided']:,} repeated feature coordinates avoided; {v['state_coordinates_exact']:,} byte-exact native feature coordinates.
- {v['tree_prediction_calls']+v['tree_prediction_calls_avoided']:,} -> {v['tree_prediction_calls']:,} same-owner prediction dispatches; all {v['tree_scores_exact']:,} original tree scores individually byte-exact.
- {v['state_invariant_terms_reused']:,} state-invariant repeated terms reused; {v['empty_economic_products_avoided']:,} empty matrix products avoided; {v['nonempty_economic_heads_retained']:,} nonempty economic groups and {v['independent_policy_heads_retained']:,} separately evaluated policy groups preserved.

## 2. Independent mature-prefix H06R4B witness

WU17 bounded witness is isolated from its incremental trajectory and storage changes. No original trajectory, surfaces, witness schedule, or observer state is changed. Independent original grid construction remains, using the causal slice sufficient for its original four bar windows and all predecessor bars. The witness never accesses a quote later than its original received frontier.

- Two alternating matched observer runs per month, across actual real quote prefixes near one-third, two-thirds, and month end. {m['events']:,} original callback observations, {m['coordinates_exact']:,} feature/forecast coordinates byte-exact, {m['witness_calls']} scheduled independent witnesses. Separately verified {m.get('unique_witnesses_exact',0)} unique mature physical-prefix witness packets byte-for-byte outside timing. Same original every-71st-event cadence. Full original quote prefix retained for the reference; no artificially restarted short tape.
- Logical prefix quote rows reconstructed: {m['full_prefix_rows']:,} -> {m['bounded_prefix_rows']:,}, {100*(1-m['bounded_prefix_rows']/m['full_prefix_rows']):.4f}% fewer. Total timed original observer {m['control_s']:.6f}s vs candidate {m['candidate_s']:.6f}s; median observer improvement {m['median_speedup']:.2f}x; {m['faster_pairs']}/18 pairs faster. This is a mature **observer-only** benchmark, using engineering fill anchors, not actual trade executions, full month bot runtime, physical copy byte counts, or future profitability evidence.
- Complete protected April diagnostic independently compared {w['witness_full_prefix_exact']} full-prefix witnesses byte-for-byte; {w['original_prefix_quote_records_reconstructed']:,} -> {w['bounded_prefix_quote_records_reconstructed']:,} original causal row reconstruction requests. Witness uses original H06R4B reference checks and all original predictions.

## 3. Complete engineering parity and throughput gate

Same true chronological April 30,000-quote replay, fixed single position and 0.01 lot, every inherited connected mechanism and all reports running. Restored WU16 source/tapes and exact package versions; control trades and native NPZ match archived WU17 hashes. Archived older menu and SQLite data intentionally not duplicated; fresh WU18 runs use the complete original comparator. Instrumented direct-reference run excluded from promotion gate.

| Run | Whole quotes/sec | Warm tail quotes/sec | Exact |
|---|---:|---:|---|
"""]
for n,r in q['runs'].items():lines.append(f"| {n} | {r['whole_qps']:.2f} | {r['tail_qps']:.2f} | {r['exact_parity']} |")
lines.append(f"""
Strict repeatability gate: combined {g['combined']}, V16-only {g['v16_only']}, witness-only {g['witness_only']}. Requires two timed candidates with exact parity that both beat every matched control's whole and tail throughput. False also includes options without two qualifying runs; see run table. Isolated acceleration is not a claim of complete-engine improvement. These tests are engineering QC, not directional training, population P&L, nor live/demo walk-forward qualification.

## 4. Reproduce / restore

- Build new native helper: `g++ -O3 -std=c++17 -fno-fast-math -ffp-contract=off -fPIC -shared work/lifecycle_population/warm_lifecycle/v16_state_packet.cpp -o work/lifecycle_population/warm_lifecycle/_v16_state_packet.so`.
- Tests: `python work/lifecycle_population/warm_lifecycle/test_v16_state_packet.py` and `python work/lifecycle_population/warm_lifecycle/test_bounded_grid_witness.py`.
- WU18 candidate: `bash recovery/run_candidate_wu18.sh --month 4 --engineering-prefix 30000 --out <new-dir>`. Flags TL_V16_STATE_PACKET / TL_GRID_WITNESS_ONLY select independently, each has its own verification flag TL_V16_STATE_VERIFY / TL_GRID_WITNESS_VERIFY. WU17 incremental and menu flags expressly disabled.
- WU16 rollback with WU18 flags clear using previous approved runner. The WU18 archive overlays WU16 fast restore + WU17 delta; no raw quote tapes included. Equivalent native output NPZ stored once with verified aliases; `python recovery/wu18_restore_evidence.py` materializes requested original paths. All per-run receipts/report comparator results preserved; full SQLite files not duplicated.
""")
(W/'README_WU18.md').write_text('\n'.join(lines)+'\n')
if chosen:
    r=pathlib.Path('recovery/run_approved_wu18.sh')
    flags=f"TL_V16_STATE_PACKET={int(chosen!='witness_only')} TL_GRID_WITNESS_ONLY={int(chosen!='v16_only')}"
    r.write_text('#!/bin/bash\n# Qualified WU18 exact flags over WU16.\nset -euo pipefail\ncd "$(dirname "$0")/.."\nexport TL_GRID_INCREMENTAL=0 TL_MENU_PAYLOAD_REUSE=0 TL_GRID_VERIFY=0 TL_V16_STATE_VERIFY=0 TL_GRID_WITNESS_VERIFY=0 '+flags+'\nexec bash recovery/run_approved_wu16.sh "$@"\n');r.chmod(0o755)

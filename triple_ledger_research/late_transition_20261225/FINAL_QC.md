# Triple Ledger — cooperative late transition and bounded storage redesign

**Status: research_unpromoted_regression_gate**. Historical 28,370-QPS checkpoint remains sealed. Protected 23,845-QPS checkpoint remains unchanged.

## Structural redesigns

- Experiment A: V12 mirrored directional paths (16 outputs / eight state paths); shared V13/V14 spread and quote clock; transient current-fill delivery V12–V16; V17/V18 retirement on row changes; V19–V21 bitset-indexed independent admission policies.
- Experiment B: A plus demand-scoped V19 output columns, V20 parent-only projections and passage feature materialization, and V21 parent/eligibility-specific head projections. All underlying evidence updates and training fields preserved.
- Experiment C: independent rollback to parent; one bounded rolling arithmetic prefix for V20, fixed V19 gap lane, allocation-reusing finite EMA/extent/streak windows and V12 mirrored paths. AVX1 -O3, strict IEEE operation order; no FMA or fast math.

## Benchmarks

| Replay | Quotes | End-to-end QPS | Operational + witness parity | Peak ledger quotes | Memory plateau |
|---|---:|---:|---|---:|---|
| freshcontrol | 1,800,000 | 21,966.33 | 57 + 14 pass | 1162 | pass |
| candidate450 | 450,000 | 16,193.24 | 57 + 14 pass | 1050 | not established |
| demand450 | 450,000 | 14,868.35 | 57 + 14 pass | 1050 | not established |
| demand1800a | 1,800,000 | 18,891.28 | 57 + 14 pass | 1162 | pass |
| slot450 | 450,000 | 16,218.66 | 57 + 14 pass | 1050 | not established |
| slot1800a | 1,800,000 | 19,344.75 | 57 + 14 pass | 1162 | pass |
| slottrain | 90,000 | 8,488.81 | 57 + 14 pass | 723 | not established |
| slotstress | 90,000 | 14,161.71 | 57 + 14 pass | 723 | not established |
| control450 | 450,000 | 15,656.31 | 57 + 14 pass | 1050 | not established |

## Gates

- two_sustained_runs_exceed_historical_peak_and_fresh_control: FAIL / not established
- all_executed_candidate_operational_and_witness_checks: PASS
- training_packet_exact: PASS
- post_warmup_memory_plateau_tested_sustained_runs: PASS
- ledger_hard_cap: PASS
- storage_unit: PASS
- weights_unchanged: PASS
- execution_unchanged: PASS

Training events: 91,519; exact against retained reference: True.

## Differential fixtures

PASS: 105,000 exact V12/V13/V14 received transitions and finite EMA recurrences; 105,000 fixed-slot prefix updates under wrap and expiry
PASS: 10800 chronological V19/V20 stages across 3 families, V21 eligible/ineligible/parentless and parented modes, complete training and operational frames byte identical
PASS: 85,000 V12 mirrored transitions and 85,000 paired V13/V14 source-market transitions, every emitted feature byte identical, dense quotes, independent spread, gaps, finite expiry and source rollover
PASS: 30,000 admission batches, all 48 authorities, independent slots, ties, duplicate origins and expiration

## Limitations

- Same September Coinexx interval, not a full-population or out-of-sample result.
- Operational demand variant rejected for speed despite exact witness continuity; no changes to the protected parent.
- Storage variant stopped after one sustained run because it missed the historical speed gate; full training and restricted-capital stress tests independently checked.
- Contemporaneous unchanged-parent short control shows environment variation; cannot isolate cause of cross-session speed differences.
- Finite storage variant uses AVX1, no fast-math or FMA.
- No training fit, no profitability certification, no MT5 deployment.
- Quote expiration totals are cumulative rather than simultaneously resident.

## Verified remote research archive

Drive: https://drive.google.com/file/d/1UCmJYmol_yGHA1bs6atO3XnL2R47WUbH/view

SHA-256: `5c8abd69b6dee8fb484d95f4f666f76a6d392edac438bf82ae47fc9d59de4bbb`

Remote bytes re-downloaded, matched locally byte-for-byte, ZIP CRC verified. No promotion or overwrite of parent.

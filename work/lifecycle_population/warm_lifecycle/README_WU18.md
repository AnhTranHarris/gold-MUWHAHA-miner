# WU18 — isolated V16 shared state packets / same-tree batch and mature independent witness

Protected parent: WU16. WU17 trajectory and storage candidates remain disabled. **Approved complete-engine execution: WU16 unchanged.** No change to training, weights, thresholds, trade authority, feature definitions, native nine-source ownership, historical frozen mask representation, BUY/SELL or Actual/Maximum Profit/Maximum Loss identity, original downstream mechanisms, or 120-second operational ledger scope. All data remains causal.

## 1. V16 exact schedule-independent state preparation

WU09 already contained an exact V16 singleton packet within an unpromoted multi-component bundle. WU18 isolates the V16 work, extends it to a bounded 1–64-row native packet, and independently batches same-model tree rows. Source and feature source hashes are checked; original frozen mask conversion remains intact.

- Generate each separate directional basis using its unchanged original code. Native C++ emits all 14 original state matrices once, in their original dtype and coordinate order. Both schedule modes consume the same immutable per-call inputs; no cached output, model weights, or state crosses a call. Maximum allocation 1,139,712 bytes; unsupported batch sizes and unusual signatures use original static.
- Side/schedule-specific Actual and virtual clipping coefficients are still computed separately but reused across seven states. Original summation order remains intact.
- For each side and schedule, the existing frozen tree receives the 7 original state row groups as one batch; distinct trees, state row outputs, and all weights stay separate. All nonempty economic and policy products retain the original arithmetic. Only truly empty economic row selections avoid a zero-length matrix product; original zero output stays unchanged.
- Fixture: 243 exercised calls across all nine decision folds (all eligible calls directly compared, 65-row paths use unchanged original static), 1–65-row shapes, signed-zero, all valid mask forms, no invalid-union bypass, independent output ownership. 2,048,470 optimized static coordinates and 10,257,408 feature coordinates directly compared byte-for-byte. 31,920 tree scores individually reference-checked; median complete V16 static throughput improvement **2.75x** over four alternating 405-call timing pairs. Synthetic fixture inputs test numerical boundaries; not historical trading results.

Protected April diagnostic, actual engine calls:
- 736 static calls / 581,440 original outputs byte-identical.
- 20,608 -> 10,304 state matrices; 3,276,672 repeated feature coordinates avoided; 3,276,672 byte-exact native feature coordinates.
- 7,140 -> 1,020 same-owner prediction dispatches; all 7,140 original tree scores individually byte-exact.
- 105,984 state-invariant repeated terms reused; 13,468 empty matrix products avoided; 7,140 nonempty economic groups and 20,608 separately evaluated policy groups preserved.

## 2. Independent mature-prefix H06R4B witness

WU17 bounded witness is isolated from its incremental trajectory and storage changes. No original trajectory, surfaces, witness schedule, or observer state is changed. Independent original grid construction remains, using the causal slice sufficient for its original four bar windows and all predecessor bars. The witness never accesses a quote later than its original received frontier.

- Two alternating matched observer runs per month, across actual real quote prefixes near one-third, two-thirds, and month end. 3,888 original callback observations, 369,792 feature/forecast coordinates byte-exact, 72 scheduled independent witnesses. Separately verified 36 unique mature physical-prefix witness packets byte-for-byte outside timing. Same original every-71st-event cadence. Full original quote prefix retained for the reference; no artificially restarted short tape.
- Logical prefix quote rows reconstructed: 334,977,126 -> 179,138, 99.9465% fewer. Total timed original observer 9.885901s vs candidate 1.022871s; median observer improvement 10.23x; 18/18 pairs faster. This is a mature **observer-only** benchmark, using engineering fill anchors, not actual trade executions, full month bot runtime, physical copy byte counts, or future profitability evidence.
- Complete protected April diagnostic independently compared 50 full-prefix witnesses byte-for-byte; 1,382,461 -> 137,167 original causal row reconstruction requests. Witness uses original H06R4B reference checks and all original predictions.

## 3. Complete engineering parity and throughput gate

Same true chronological April 30,000-quote replay, fixed single position and 0.01 lot, every inherited connected mechanism and all reports running. Restored WU16 source/tapes and exact package versions; control trades and native NPZ match archived WU17 hashes. Archived older menu and SQLite data intentionally not duplicated; fresh WU18 runs use the complete original comparator. Instrumented direct-reference run excluded from promotion gate.

| Run | Whole quotes/sec | Warm tail quotes/sec | Exact |
|---|---:|---:|---|

| wu18_control | 465.82 | 680.83 | True |
| wu18_verify | 449.59 | 649.45 | True |
| wu18_combined | 455.18 | 638.57 | True |
| wu18_control_repeat | 454.39 | 648.77 | True |
| wu18_combined_repeat | 473.53 | 673.14 | True |
| wu18_v16_only | 459.42 | 657.95 | True |
| wu18_v16_only_repeat | 441.38 | 630.35 | True |
| wu18_witness_only | 455.71 | 640.20 | True |

Strict repeatability gate: combined False, V16-only False, witness-only False. Requires two timed candidates with exact parity that both beat every matched control's whole and tail throughput. False also includes options without two qualifying runs; see run table. Isolated acceleration is not a claim of complete-engine improvement. These tests are engineering QC, not directional training, population P&L, nor live/demo walk-forward qualification.

## 4. Reproduce / restore

- Build new native helper: `g++ -O3 -std=c++17 -fno-fast-math -ffp-contract=off -fPIC -shared work/lifecycle_population/warm_lifecycle/v16_state_packet.cpp -o work/lifecycle_population/warm_lifecycle/_v16_state_packet.so`.
- Tests: `python work/lifecycle_population/warm_lifecycle/test_v16_state_packet.py` and `python work/lifecycle_population/warm_lifecycle/test_bounded_grid_witness.py`.
- WU18 candidate: `bash recovery/run_candidate_wu18.sh --month 4 --engineering-prefix 30000 --out <new-dir>`. Flags TL_V16_STATE_PACKET / TL_GRID_WITNESS_ONLY select independently, each has its own verification flag TL_V16_STATE_VERIFY / TL_GRID_WITNESS_VERIFY. WU17 incremental and menu flags expressly disabled.
- WU16 rollback with WU18 flags clear using previous approved runner. The WU18 archive overlays WU16 fast restore + WU17 delta; no raw quote tapes included. Equivalent native output NPZ stored once with verified aliases; `python recovery/wu18_restore_evidence.py` materializes requested original paths. All per-run receipts/report comparator results preserved; full SQLite files not duplicated.


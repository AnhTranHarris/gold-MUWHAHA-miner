# WU17 — exact downstream trajectory and independent witness reuse; report-only menu normalization

Protected parent: WU16. No trade authority, ledger, specialist, model weights, BUY/SELL separation, original mathematical feature, lookback, accounting, learning rule or 120-second operational ledger scope was removed. WU17 does not add any future quote access; it is computational engineering, not fitting. **Approved execution: WU16 unchanged.**

## Native H06R4A/B trajectory and independent witness

Original observer reconstructs its trajectory from the original fill on every observation. The incremental C++ owner (trade, direction) advances the original natural event clock, retains prior event features, treats forced endpoints as ephemeral, and retires expired states. Original grid feature arithmetic and output layout are preserved. The independent witness still uses the original grid builder, given the exact received causal slice starting at the earliest required predecessor/completed observed bars across all four original bar windows. It is independent of the incremental state.

- Nine original real-tick decision months, both sides, three frontiers per fold: 864 original grid outputs, 54 independent full-prefix witness comparisons, and all recorded fixture surface forecasts exact (96). Witness rows reconstructed: 215,320,474 -> 83,036; (215,237,438 fewer, 99.9614% reduction); isolated witness wall time 5.001639s -> 0.007425s (673.6x). This counts logical quote records in reconstruction, **not bytes of physical copies, cross-host speed or complete-system throughput**.
- Complete protected April engineering run: 3,484 directly compared grid events; 50 independent full-prefix witnesses exact; trajectory quote visits 463,044 -> 8,096; feature emissions 50,641 -> 3,484. Peak 4 resident grid states, 52 retired, max observed age 29929 ms.
- Original H06R4D single-event surface invocation skips only the five empty group scans per valid single-event request, retaining separate products, weights and original math. Full diagnostic 6,968 byte-identical predictions / 34,840 empty scans avoided. Other shapes use original predictor.

## Report-only immutable menu payload sharing

HFT7/HFT9/PLERCI record payloads are keyed by exact dtype/shape/bytes, separately from each recipient metadata/identity. A bounded frontier-local cache and SHA-256 checked normalized disk table store arrays once; every original tuple is reconstructed by the reader regardless of whether the flag is enabled. Invalid layouts keep their original path. No forecast input or learner is relying on this normalized table.

- Menu-only real-record fixture: 11,604 original encoded records recovered byte-for-byte; 1,135 unique payloads, database 8,232,960 -> 4,022,272 bytes (51.14% reduction).
- Full April spool: 21,032,960 -> 16,834,560 bytes (19.96% reduction). Physical schema intentionally differs; reconstructed original menu rows, all other evidence and all outputs match. No raw tick data copied.
- Full diagnostic/output parity: 736 offers, 27 settled trades, all 17 native output arrays, 4,020 menu fields, 76 early fields, 66,358 research evidence records, 567 shared lane packets, 203 frontiers, 2,673 account-path records, complete inherited lifecycle and canonical HFT receipts exact.

## Same-host protected engineering benchmark

Each run uses the same chronological 30,000 April Coinexx quotes and full WU16 protected settings. Whole speed includes initialization; tail starts at the fixed first checkpoint. The instrumented original-reference run is excluded from promotion decisions.

| Run | Whole quotes/sec | Tail quotes/sec | Exact |
|---|---:|---:|---|

| wu17_control | 433.23 | 628.44 | True |
| wu17_verify | 430.37 | 603.25 | True |
| wu17_candidate | 388.78 | 553.17 | True |
| wu17_candidate_repeat | 426.34 | 616.95 | True |
| wu17_control_repeat | 406.29 | 570.12 | True |
| wu17_grid_only | 416.77 | 601.29 | True |
| wu17_grid_only_repeat | 449.38 | 634.53 | True |
| wu17_grid_control_repeat | 433.83 | 609.80 | True |

Strict two-candidate / all matching controls gate for whole and tail speed: combined **False**, grid-only **False**. No promotion based solely on isolated microbenchmarks. Neither the fixture nor the 30k engineering benchmark is a full-month performance report, walk-forward profitability or live-demo qualification.

## Next measured priority

The protected tail profile still attributes 2.079 instrumented seconds to 733 V16 static calls, 3.255 seconds to dependency-group batch handling, and 4.142 seconds to 202 observer captures. V16 repeats source-equivalent state feature preparation across its two schedule modes; investigate exact shared feature inputs, distinct policy/head evaluation, and original callback ordering rather than merging independent outputs. Time the bounded witness in a genuinely mature causal run before promoting it separately.

## Reproduction and recovery

- Build: `python work/lifecycle_population/warm_lifecycle/build_incremental_grid.py`.
- WU16 control: `bash recovery/run_approved_wu16.sh --month 4 --engineering-prefix 30000 --out <new-dir>` with both WU17 flags clear.
- Candidate: `bash recovery/run_candidate_wu17.sh --month 4 --engineering-prefix 30000 --out <new-dir>`. Set `TL_MENU_PAYLOAD_REUSE=0` to isolate grid, `TL_GRID_VERIFY=1` to compare original reference each event, `TL_GRID_INCREMENTAL=0` to isolate report storage.
- Recovery: WU16 fast restore + compact WU17 overlay, pinned base source/tapes; complete receipts included (not full SQLite databases). Identical native NPZ files are stored once; `python recovery/wu17_restore_evidence.py` reconstructs every named alias from the verified canonical output if desired. Full spool values can be reproduced using the comparator. Rollback: WU16 original launcher / flags clear.


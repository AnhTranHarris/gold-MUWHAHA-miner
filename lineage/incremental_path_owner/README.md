# Incremental broad path and V11 source ownership — 2026-12-24

Parent trading checkpoint e57dd2afd4311a1e5b8d53fa9f7ecb132231f03f; parent bundle SHA256 b809aead29dcde703a61f0b8c21bb00b3cd90b58b6e54df280a9ce2beb13c1ad. Audit checkpoint 11b3c3ec81f4aa02b6c67e92ad017d339a9e91d6. Research candidate, not a deployed EA or economically qualified policy.

## Preserved conceptual lineage
- V11 acquisition/distribution and recovery trigger, spread/velocity, 2/10/30/120-second windows, original 16-quote lag, exact feature order and independent source authorities preserved. The inherited source-family function may hold a family across calendar months; it is not necessarily a monthly reset in authorized deployment. No changes to family availability or frozen parameters; no additional renewal/reset.
- Replace family-wide copied raw quote vector with received-only view and explicit active read frontier. Four extrema deques retain only active identity metadata. No raw copies. The source view may reference >1200 observations on synthetic high-density input because market sensors are distinct from capped raw trading ledgers.
- Broad V8–V10 trajectories and V11 transition basis remain distinct, preserving executable-side occupancy, additive path area, lag, directional extrema order, sign runs, and current threshold ranks. Dyadic node composition stores received increments once; circular keys invalidate retired identities; exact sorted side ranks remain current-price dependent. Fixed 876448-byte owner vs 34072-byte former block owner. Fixed additional workspace 842376 bytes deliberately buys fewer redundant raw increments. Other V6/V7/V11 trajectory features remain active.
- Native execution borrows the authenticated NumPy memmap used by the received source. Python retains ownership lifetime. Original chronological owner_step and received-prefix ABI remain. Operational Linux replay advisories discharge obsolete mapped pages on coarse frontiers (one-hour raw-market horizon plus two-minute guard and 1024 increment lag). Advisories do not truncate data or change outcomes. File-backed pages can refault; separate from retained trading memory. No claim every old raw lookup is removed.
- R03, 120-second market-time ledger expiration and 1200 received quote hard limit (550 informational benchmark) unchanged. No trading mechanism disabled.

## Measured QC
test_v11.cpp used 1.2M real ticks plus two 50k synthetic cases, including high density, equal timestamps, gap, family/calendar boundaries. All 1.3M events, outputs and recursive state matched without mismatches. Real active view peak 1050, inherited raw vector capacity 2,097,152 Q records, redesigned copy bytes 0. whole_engine_bounded/test_path.cpp: 14,155 packet oracle cases, zero bit mismatches, max difference zero; fixed cache.

Matched 90k operational witness, offset 5,015,135, chunk 317, phase timers enabled, one run per variant same environment: 36/36 output and summary comparisons. Parent 4547.81 QPS vs final 4950.63 QPS (+8.86%). Same 1008 fills/1007 settlements, balance 36151 cents. Raw path visits 1,029,265 -> 89,970 (-91.26%). Broad phase timing varied: final 2.506s vs parent 2.464s. Raw-visit reduction does not guarantee proportional CPU speed.

Sustained 1.2M operational replay: 5899.93 QPS, 2683 fills/settlements, exact 23 non-timing metrics and ledger-window equality vs prior sealed audit, ending balance 713 cents; economic survivability failed. Prior long audit 6337.33 QPS in previous environment; not a controlled comparison, and 30k gate still fails. All incoming ticks processed. Ledger peak 1050, final 844, count evictions 0, 14 expired counterfactual labels censored; no archive rows. Raw increments 13,421,283 -> 1,199,927, 91.06% fewer. Residual node/rank computations remain measurable.

Peak RSS 405.02 MiB vs prior audit 471.67; anonymous RAM 269.26 -> 277.55 MiB at 50k–1.15M (8.29 MiB vs 51.70 prior), latter approx plateau. Existing warmup-excluded four-frontier median 394.40 -> 404.42 MiB; 12.52 MiB/million vs 64 threshold: gate passes. One mapped quote file in smaps; advisory 18,587,648 bytes cumulatively released in 18 calls; file-backed resident pages still rose to 16.27 MiB at 1.15M; physical working state not inferred solely from RSS. Finite test; further longer varied replays and allocation attribution required.

Synthetic 100 quotes/market second, 24,000 ticks: all processed, cap peak/resident 1200; 22,800 count evictions, 175 counterfactual labels censored; same entries/settlements/balance and ledger counts as prior synthetic checkpoint. Capacity QC, no economic inference.

## Reproduction
Use sealed bundle restore_and_run.py, protected runtime, Python pinned requirements.
1. python lineage/chronological_delivery/build.py /fresh/private/stage --runtime /protected/triple_ledger_cumulative
2. cp /fresh/private/stage/engine_aovl_native_retention.so candidate/engine_aovl_historical_independence.so
3. python lineage/single_execution_owner/build_owner.py
4. python lineage/incremental_path_owner/seal.py

Source script overlays V11 after earlier chronological, operational source and ledger overlays. No protected source write. New C ABI owner_create_from_source and matching Python binding must ship together. test_v11.cpp uses inherited source_month.hpp, reference snapshot and generated header in this directory. See receipts/incremental_path_owner_receipt.json and logs. make_receipt.py aggregates exact evidence; external monitor has no trading logic. Repo delta is relative to parent bundle source, not standalone repository/runtime.

## Next gate
No promotion. Target remaining broad DataPlane::make (V6/V7/V11 time sampling/feature overlap, dyadic rank/join CPU, independent heads and model preparation), V16–V21 callbacks, paired transitions. Quantify exact per-sensor cost and stale evidence callbacks, address old source lookup/page refault patterns; do not prune specialized economic intelligence or skip genuine decisions. Retain prior checkpoint as rollback. Full 71,794,750-quote trading outcomes, independent walk-forward survival, 30k QPS and MT5 port remain unresolved.

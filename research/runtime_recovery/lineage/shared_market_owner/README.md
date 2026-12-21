# Shared chronological market owner, cooperative path and paired HFT checkpoint
Predecessor: a3796e85bfa9269767d1c100d8fb41d7d955a8b0, sealed Drive archive SHA256 ece189339730132dbad86bfececf91a78e75cf5cece23a93337afd70293a7e51.

## Operational contract
- One native R1/R2/broad R123 chronological clock, initialized once by the execution owner, consumed via direct shared-library ABI. The source bridge must bind that exact library. The operational owner fails closed in absence of the shared ABI; the old full-quote R123 geometry remains only as a source-level offline extraction/QC reference.
- One exact rolling raw quote/prefix tape <= 3,600,000 ms; 11 distinct exact windows. Source's inherited capped 4h coordinate reuses its 1h window with the original 4h denominator. Broad's true 4h window uses previously retired rows summarized into 5-second buckets: first endpoint/prefix, extrema and ordinal. Monotone bucket extrema; no old tick path. Exclude the entire bucket intersecting the 4h cutoff, rather than reading any future quote or reconstructing that bucket. At most 5 seconds of boundary quotes omitted. No fit or model substitutions. Frozen broad model sees intentionally different boundary features; this is **not** model-output parity against predecessor.
- Three fixed transient geometry state snapshots support source decisions on the previous two received ordinals, including received-gap boundaries. The snapshots hold primitive endpoints, extrema, directional state and matured scalar evidence, not historical quote trajectories; stale requests fail closed. One clock-probe maturation stream shared, expires by original 120s fill-time contract. Underlying tape remains a read-only replay adapter; single MT5 EA still needs bounded received-quote adapter rather than mapping file history.
- Broad V8/V9/V10 196 coordinates computed in one backward suffix traversal. Independent original feature heads and formulas retained; prefix composition uses exact bid/ask increments and time-area algebra before normalization.
- Reuse the broad raw V16 feature vector in the diagnostic R99/R61 geometry basis, bounded by the common one-hour frontier. Reuse 140 shared Fourier accumulations across sides; 18 side-specific mask projections remain separate. Original diagnostic hashes can change after sparse gaps when old count windows would reach past the one-hour raw frontier.
- Actual and corrective HFT menus preserve their own independently executed state and authorities. A common position (fill, side, order identity) shares one path calculation and immutable current packet. Separate path state is allocated when lanes diverge; a surviving lane continues independently. Share HFT7/HFT9 geometry with cached menu for exact identity only. No trade/risk/corrective authority merged or disabled.
- Remaining distinct 120s Market and R99/DC/HFT geometry families have different gap handling/formulas; they are not falsely merged. Compact prior/long market state and directional change counts can have influence beyond an hour; this is market context, not a raw ledger archive. Downstream pair engine still runs separate causal account continuations; release/support and whole engine need further profiling. No new raw ledger retention authorized.

## Rebuild
From archive root:
```sh
g++ -O3 -std=c++17 -ffp-contract=off -shared -fPIC lineage/event_policy_plane/geometry.cpp -o lineage/event_policy_plane/geometry.so
python lineage/single_execution_owner/build_owner.py
python seal_candidate.py
```
Use pinned dependency overlay and protected runtime with restore_and_run.py. No modified protected files. QC harnesses:
```sh
g++ -O3 -std=c++20 -ffp-contract=off lineage/shared_market_owner/qc.cpp -ldl -o /tmp/tl_market_qc
/tmp/tl_market_qc TAPE OFFSET N ./lineage/event_policy_plane/geometry.so PREDECESSOR/lineage/event_policy_plane/geometry.so BASELINE.pred
g++ -O3 -std=c++20 -ffp-contract=off lineage/shared_market_owner/pair_qc.cpp -o /tmp/tl_pair_qc
/tmp/tl_pair_qc TAPE OFFSET ./lineage/native_lifecycle/hft_9.bin /tmp/tl_pair_qc_receipt
```
QC oracle reconstructs reference aggregates only in test process; actual runtime uses no such reconstruction. Pair divergence schedule is a contrived QC scenario on real received quotes, not a trading result. The official runtime replay retained all output diagnostics. See ../../receipts/shared_market_owner_receipt.json and raw logs. Do not infer profitability or live readiness: absolute 30k QPS, full population, unseen walk-forward and MT5 remain unqualified.

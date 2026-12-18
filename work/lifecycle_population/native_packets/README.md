# Native specialist inference packets — exact engineering overlay

Our mission remains the full inherited Triple Ledger system, improved through additive, highly advanced cooperative adaptive intelligence, with genuine walk-forward survivability as the objective.

Parent: `54ee0fb42c2fd65e8ed6b26c1020dbddec68d439` (native dispatch deep). The protected canonical reference remains `66e453a1956872c28f05e9d72baf4850cec20d17`. No parent source files are edited by this overlay. The original runners remain available.

## Scope

This is computational fusion, not predictive feature/model fusion. Two complete existing specialist stage packets run through C++: V19 and V20. Each original feature, frozen coefficient, random-feature projection, separate BUY and SELL head, gate, paired and direct head, calibration, ordering and policy remains distinct. V19 emits 854 float64 fields plus 48 independent int32 decisions and float32 priorities; V20 emits 696 plus 40. All original three stages remain. The original native stage-route kernel is included with its established logic. Original NumPy ufunc and matrix product semantics are used where numerical equivalence matters; the surrounding assembly, normalization, routing and receiver transport are native. Builds disable fast-math and floating-point contraction.

Both allocated and direct-buffer variants are separate candidates. In direct mode the original R132 receiver acquires its callback at its existing initialization point, exactly once, with source pin enforcement; the callback writes into the caller's final buffers. An earlier attempt to rebind an already-bound recipient was correctly rejected and abandoned. No asynchronous work or retained market/output buffer references are introduced. The original owner retains the stage-origin and wait state, and delay calibration is re-read on each stage. Unsupported layout and finite-domain cases execute the original path. The kernel does not add a market-history store. Causal chronology, 120-second rolling limits, loss/profit influence configuration, frozen models, entry/hold/exits/account pathways and position sizing are not changed. No refitting or future-information use is introduced.

## Qualification

- Source fixtures exercise every frozen bundle 1–9, every parent direction pair and all three stages; the captured input features are from January, not a nine-month account replay. Compare output bytes and actual reference owner state, including 2,430 full packet calls and 24,000 model/gate head evaluations per variant.
- January 30,000 chronological quote source trace and settled trade CSV must match the deep parent; policy/priority bytes and native stage state are also compared in parity mode. Actual R132 receiver is tested. Changes in diagnostic counters are explicitly reconciled rather than hidden.
- Warm-bundle packet microbenchmark compares existing deep accelerated Python-owned stages against direct C++ packets, A/B/B/A; excludes initialization and hash time. This is packet throughput, **not quote throughput**. Frozen-model inputs and outputs remain equal.
- 100,000-quote chronological replays are timed without tracing or duplicate inference. End-to-end receipt and trade CSV equality are required. `qualification.json` records observed throughput including initialization; supplementary steady-window rates are separate. Reference and candidates run serially to avoid concurrent benchmark load.
- No full-population replay or independent new out-of-sample/MT5 demo results are claimed. The overlay is a reversible engineering candidate only; wider chronological validation proceeds before production promotion.

## Reproduction (restored pinned environment)

From `work/lifecycle_population`:

```bash
python native_packets/build.py
python native_packets/test_packets.py
TL_PACKET_TRANSPORT=direct python native_packets/test_packets.py
python native_packets/test_edges.py
python native_packets/bench_warm.py
TL_PACKET_TRANSPORT=allocated python native_packets/bench_warm.py
TL_PACKET_PARITY=1 TL_SOURCE_TRACE=1 bash native_packets/launch.sh january native_packets/full_parity30k --prefix 30000
TL_PACKET_TRANSPORT=direct TL_PACKET_PARITY=1 TL_SOURCE_TRACE=1 bash native_packets/launch.sh january native_packets/direct_parity30k_v2 --prefix 30000
TL_DISPATCH_STAGE=deep bash native_dispatch/launch.sh january native_packets/parent100k --prefix 100000
bash native_packets/launch.sh january native_packets/native100k --prefix 100000
TL_PACKET_TRANSPORT=direct bash native_packets/launch.sh january native_packets/direct100k --prefix 100000
python native_packets/qualify.py
```

Use new output directories, or restore the included receipts. January engineering launcher deliberately refuses protected-month operation pending wider qualification. Original quote tapes and model assets are referenced, not replicated by the checkpoint. Rollback is the prior deep launcher or canonical original launcher; neither is overwritten.

## Disposition (2026-12-17 CT)

Two identical uninstrumented 100,000-quote pairs: allocated packets improve the complete engine by 7.27% and 3.62%; pooled 1564 → 1648 quotes/s (+5.34%). Direct output is exact but inconsistent (-16.21% and +6.34%, pooled -5.82%); do not promote it. Both warm frozen packet microbenchmarks preserved the exact checksum; allocated 3.70x and direct 3.88x versus their respective existing deep reference. These are local packet timings, not overall quote speed. The allocated implementation is preferred **for the next engineering qualification**, not a replacement for canonical or live deployment.

All six timed runs had 300 opportunities and 121 closed 0.01-lot trades, identical trade CSV bytes, ending balance $99,981.94, unchanged native lifecycle and ledger receipts. The 30k trace comparison matched all 85,666 traced source calls. Edge fixtures verified changing direction, threshold, clock gaps and original-layout fallback. January uses inherited cold-path availability; later warm frozen bundles were tested at packet level rather than on later months' full market chronology. Loss ledger entry influence remains disabled by the established engineering configuration, not by this optimization.

Next: profile the updated engine without trace overhead; earlier profiles nominate V7, R5 and V4 source calculation as candidates for exact whole-packet native migration. Do not assume the older ranking is still current. Keep separate feature/head outputs and their causal ordering, and use the real full-engine benchmark to decide promotion.

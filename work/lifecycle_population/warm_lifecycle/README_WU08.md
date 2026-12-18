# WU08 — exact independent V15 + regime scoring, bounded report-byte reuse

Parent WU07 commit 27ecb08204348388539de4476b8af329d73bf632. The previous execution host reset; restore the checksum-pinned WU07 archive and its dependencies, then apply this delta. Rebuild only the new C++ library, not the model or quote tapes. WU07 is the intact rollback. No fitting, changed threshold, altered BUY/SELL authority, new lookback, removed ledger, lost evidence, or new future information. Existing 120-second operational window, established three-ledger authority configuration and all entry/hold/early exit/trailing/profit/account mechanisms remain intact.

## Native cooperative scoring

V15 reuses the existing native geometry and preserves the original nine independent matrix products in each schedule (three cost heads plus global/Actual/perfect heads per BUY and SELL). Original per-head, one-element NumPy tanh operations are preserved exactly, not replaced by C++ libm. The C++17 score packet calculates each side's four original risk/profit scores and three cost scores in identical float32 expression order with original clipping (including signed zero). It does not merge models, blend independent weights, or change cohort adjustments, geometry, raw head fields, or route/target policies.

V17's separate regime-conditioned head still performs its four independent products per side/schedule (global, Actual, virtual, paired). The source-pinned frozen AST changes only the final quality/correction expression dispatch. The common virtual offset is calculated once without changing arithmetic order. The existing inherited 65/35 structural/regime cooperation and all seven structural state heads remain as WU07. Both mechanisms fall back to their original computation for ineligible layouts or multirow queries. Full static output exact fixture comparison includes reused original raw head data; no predictions cached across events.

## Report-only byte codec

Keep the exact existing typed serialization, zlib level 1, SQLite schema, identities, all immutable evidence rows, sequence, transaction commits, maturity checks, disk-backed finalization and receipt references. Use store-local, bounded byte LRUs for compression and decompression; keys are exact bytes (not hashes used as equality), values immutable bytes. Every decode still reconstructs its own object; no shared mutable decoded record. The fixed 1 MiB accounted budget and 2,048-entry maximum per direction (2 MiB accounted per store, not an RSS measurement) include a conservative per-entry allowance. Large inputs bypass; capacity evicts entries, durable frontier commits, finish and close clear caches. No model inference reaches this report-only cache. Independent recipients keep their own key/transaction/delivery; unchanged compressed byte representation can be compared directly in original SQLite tables. Cache metrics are aggregate hits and misses plus per-store peaks, not predictions.

## Reproduction and exact verification

```bash
W=work/lifecycle_population/warm_lifecycle
g++ -O3 -std=c++17 -fno-fast-math -ffp-contract=off -shared -fPIC "$W/cooperative_score_packet.cpp" -o "$W/_cooperative_score_packet.so"
python "$W/test_cooperative_score_reuse.py"
python "$W/bench_cooperative_score_reuse.py"
export TL_STATE_REUSE=1 TL_FORMATION_REUSE=1 TL_COMPILED_REUSE=1 TL_JIT_TIMING=1 TL_V17_SCORE_REUSE=1
TL_COOPERATIVE_SCORE_REUSE=1 TL_REPORT_CODEC_REUSE=1 bash recovery/wu05_run.sh wu08_candidate
```

Both new flags are separately opt-in, included in restart scope, and require the complete qualified rolling delivery (scoring also requires state reuse, codec requires disk-backed research spool). TL_COOPERATIVE_SCORE_VERIFY=1 additionally checks every complete native score packet against the original NumPy score expressions. No rounding or tolerances. Existing WU07 flags without either new flag remain the control. Compatible CPU/compiler/NumPy/BLAS and source must be requalified if they change.

Raw tests: 512 V15 score/cost, 512 regime score/correction packets including signed-zero/subnormal boundaries. 432 complete V15 static packets plus 432 complete V17 static packets across all nine frozen folds and multirow original fallbacks. Exact codec fixture exercises repeated and unique payloads, byte equality with original zlib, eviction/limits, isolated decoded records, durable frontiers and exact SQLite compressed bytes. All tests pass.

Isolated complete static callback benchmarks: 768 events per arm across eight active frozen model folds; exact parity before four alternate AB/BA runs. Median V15 throughput improvement 169.37% (2.69x); median full V17 with regime scoring improvement 5.34% with noticeable variance (one negative pair). These are specialist callback rates, not whole-system throughput or proof on other hosts.


## Protected replay performance

| Run | Processing seconds | Complete quotes/sec | Engine tail quotes/sec (125 to 30k) |
|---|---:|---:|---:|
| wu08_control | 61.557 | 487.35 | 713.94 |
| wu08_control_repeat | 57.354 | 523.06 | 741.96 |
| wu08_candidate | 61.965 | 484.15 | 708.79 |
| wu08_candidate_repeat | 59.602 | 503.34 | 716.84 |
| wu08_score_only | 56.606 | 529.97 | 763.93 |

Scoring only: **+1.32% complete and +2.96% engine-tail** vs the faster fresh control. Limited engineering qualification for this opt-in path; further speed repeats needed because control variation exceeds the observed gain. Combined candidates did not reliably exceed the controls, so the report reuse flag remains disabled (not performance-approved). Each full replay retained 267 opportunities, 41 settled trades, 17 byte-exact native arrays, 1660 menu fields, 85 Early Exit fields, 87015 evidence rows, 870 lane packets, 225 frontiers and 3685 account rows. Direct oracle: 65,032 V15 fields + 23,640 regime fields exact. All six qualified compilation signatures hit, zero misses. Restored WU07 journal and native outputs byte-identical.

Scoring preserved 53,208 V15 and 47,280 regime independent matrix products; 100,504 V15 clip dispatches computed natively; 11,820 duplicate regime offset subtractions avoided. Codec avoided 9,496 compressions and 4,105 decompressions but cache lookup, eviction and retention overhead prevented a demonstrated whole-runtime speedup. Codec stays separately selectable for future work.

No inference/decision simplification or decimal rounding. These results are engineering measurements from the fixed August 30,000-quote window, not training results, a nine-month baseline, or live performance.

The diagnostic tail-only cProfile replay excludes startup and terminal export and is instrumented (not a speed comparison). See the dedicated profile summary for the next computational targets.

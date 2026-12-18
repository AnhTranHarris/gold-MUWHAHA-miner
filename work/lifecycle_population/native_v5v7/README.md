# Exact V5/V7 and receiver-view acceleration — 2026-12-18

**Preferred for the next January chronological engineering run.** The active execution parent is the previously approved native_source_packets build (a1a7db497b60470f524e01d0d3460725e53c71c7). The previous experimental cooperative packet branch (ece23526688432070a7a7046160a90abf75dc543) is retained for research and is not activated. No change to the three-ledger roles, original model assets, separate BUY/SELL specialists, original adaptive maturity rules, 120-second operational ledger contract or established engineering trade configuration. No new market history retained by this adapter, no missing callbacks substituted with archived outputs, no distinct inference head removed.

## Measured bottlenecks

Same previously selected random 30,000 January Coinexx quotes, seed 20261218, starting zero-based ordinal 3,292,073. Original complete tape hash verified; only this chronological view received. Cold initialization. Python profiling after first 1,025 quotes: 321,193 arr() receiver calls, 63,833 R132 view() calls, V5 callback 631 / 1.519 s cumulative and V7 calculate 631 / 0.783 s cumulative. V7 membership processing 0.417 s cumulative, including distance calculation 0.333 s. Inclusive times overlap; do not add them or extrapolate from the profiler. Native sample results saved separately. Lazy JIT compilation was also visible after initial block. No model fitting or future-quote authority added by this stage.

## Exact changes

1. Existing borrowed pointer arrays already use zero-copy native memory; replace **ctypes array construction and Python layout dispatch**, not data or execution. Same pointer, byte length, dtype, shape, writability, alignment and non-owning contract. Memoryview base retained; original fallback on structured dtypes, zero length, unsupported input. Existing synchronous native owner is responsible for pointer lifetime. Original owner never replaced. R132 view path preserves its original callback and logic. Per candidate run 322,087 arr and 65,849 R132 view calls use native implementation; 10,868 unsupported arr layouts retain the original path. No claim that the existing pointer views copied quote data.
2. V5 retains all 19 calibrated experts, full-shape original Static_fusion and Context_authority model calls, original prefix/matured-label owner and speculative final row semantics. Compute identical basis and scaler/context transforms once for the current/new prefix rows, preserving original matrix shapes. Prepare 492-field output directly without rebuilding 12 direction, 12 opportunity and 48 threshold columns as separate Python stack objects. Actual 661 calls, 1,198 newly computed prefix rows. All original V5 prediction and online state functions are called.
3. V7 retains all independent Ridge, narrow and broad tree model outputs, and original 96 prototypes. Reuse double-precision frozen center conversion and center norms (same sklearn one-chunk dense numerical expressions); retain original dot products, float32 cast before clipping, complete 96 distances, argpartition and weight arithmetic. This avoids about 64,978,944 bytes of repeated transient centroid conversion and 8,122,368 repeated squared-norm terms in the random window. These are aggregate allocation/computation estimates, not peak memory savings. Frozen calibration only; no adaptive market-row caching.

## Engineering qualification

- Random 30k source parity: all 85,007 source callback digests, trade rows, stable accounting fields and offer coverage exactly matched. Direct numerical checks: 661 V5 output packets, 1,198 V5 basis/expert/feature rows, 661 complete V7 distance matrices and final membership outputs. Same registered model calls, no source packet fallback in V5 packing or V7 membership.
- Boundary fixtures: native receiver view aliasing, all common signed/unsigned/floating dtypes, zero-length/byte-swapped fallback, misaligned address; 132 V7 prototype/market feature boundary tests. Independent V5 adaptive owner fixture: 12 variable prefix calls, 97 recomputed rows, one real prefix invalidation, exact independent full-prefix packet bytes.
- Same window, serial A/B/B/A, clean timing after first 1,025 quotes: 1,583.90 -> 1,715.87 wall quotes/s (+8.33%); process CPU-normalized throughput 1,587.67 -> 1,720.82 (+8.39%). Both pairs positive (+9.61%, +7.16% wall), process CPU / wall ratio 99.76% vs 99.71%. This is CPU execution overhead, not primarily host waiting, on this measured window. Engine startup-inclusive +1.16%; whole launch +0.20%. Initialization remains significant for 30k runs. Different market windows/hosts cannot be used to claim the old 1,906 measurement has increased by exactly 8.33%.
- New general January launcher separately replayed original 30k prefix, all 85,666 source callback digests and trade bytes identical to previous approved trace. No future protected fold or live MT5 authorization. Total 170,673 exact callback matches across two different chronological windows. Old qualified launcher available for immediate rollback.

## Reproduce

From work/lifecycle_population in the existing pinned environment, restore the prior recovery archive and this delta. Build with the pinned Python/NumPy/C++ toolchain; no fast math.

```bash
python native_v5v7/build.py
python native_v5v7/test_edges.py
python native_v5v7/test_v5_prefix.py
TL_V5V7_PROFILE=1 bash native_v5v7/launch.sh january "$PWD/native_v5v7/profile_random30k" --prefix 30000
TL_SOURCE_TRACE=1 TL_V5V7_CANDIDATE=0 bash native_v5v7/launch.sh january "$PWD/native_v5v7/reference_trace30k" --prefix 30000
TL_SOURCE_TRACE=1 TL_V5V7_CANDIDATE=1 TL_V5V7_PARITY=1 bash native_v5v7/launch.sh january "$PWD/native_v5v7/parity_random30k" --prefix 30000
# Clean repeated timed runs: A/B/B/A, TL_V5V7_TIMING=1, TL_V5V7_CANDIDATE=0/1/1/0,
# outputs parentA, candidateB, candidateB2, parentA2, --prefix 30000.
TL_SOURCE_TRACE=1 bash native_v5v7/approved_launch.sh january "$PWD/native_v5v7/approved_prefix30k" --prefix 30000
python native_v5v7/qualify.py
```

Use fresh output directories. The approved_launcher is for the same January engineering scope as its parent. Its optional `TL_V5V7_STAGE=views|v5|v7|all` controls only acceleration, not specialist availability. Default all, previously approved parent is native_source_packets/launch.sh. The prior V18 warm-path calibration concern remains separate from optimization. Next target: the remaining native engine policy projection work, V18 received orchestration, startup compilation/loading separately from sustained runtime, and actual warm-month causal qualification.

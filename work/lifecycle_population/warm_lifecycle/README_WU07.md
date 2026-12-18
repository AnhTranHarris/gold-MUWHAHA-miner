# WU07 — sustained V17 seven-state independent prediction packet

Parent: WU06 commit 56fad29a5ec559f836d7547ab0557f40ab2233e2. WU06 was restored from the checksum-verified chain after a host reset. Restore the original protected runtime, WU06 and WU07 deltas in that order. Exact inherited model weights, separate BUY/SELL structural, Actual, Maximum Profit and conditioned value heads, the separate regime head, all seven state outputs in each mode, thresholds, lookbacks, rolling 120-second operational boundaries, trading logic, all downstream mechanisms and research delivery are unchanged. No fitting, altered authority, removal of candidates or rounding.

## Implementation

WU05 already prepared and reused the exact state input design for the two frozen schedules. WU07 preserves those 7 × 269 values in a contiguous 7 × 1 × 269 view, rather than constructing seven Python slice objects. This permits **seven independent singleton matrix products** (1 × 269 @ 269 × 4), batched in NumPy, rather than a different 7-row matrix product or a combined learned model. It preserves the original multiplication dimensions and the side/schedule's independent weights. The structural, actual and virtual heads still perform their original matrix products. A C++17 kernel consumes their independent outputs plus the seven original state-head outputs, and evaluates the original score and correction expressions in exact float32 operation order. It reuses `vi-.5`, `ac[0]-rt`, and the per-state product/difference common to the two state scores without reassociation. It does not replace or approximate any head. The existing regime head still executes independently; the inherited 65/35 cooperation remains unchanged.

The kernel is eligible only for the source-pinned frozen singleton path, with exact dtype, layout and dimensions (including NumPy aligned contiguous buffers). Other inputs, e.g. multirow training or a differently laid out model, follow the exact WU06 arithmetic and per-state multiplication. No persistent quote-derived prediction or output cache; state input packet scope expires at end of the synchronous callback. Preserve WU06 as fallback and do not assume equivalence across different numerical libraries/platforms without requalification.

## Build and reproduce

```bash
W=work/lifecycle_population/warm_lifecycle
g++ -O3 -std=c++17 -fno-fast-math -ffp-contract=off -shared -fPIC "$W/v17_score_packet.cpp" -o "$W/_v17_score_packet.so"
python "$W/test_v17_score_reuse.py"
python "$W/bench_v17_score_reuse.py"
export TL_STATE_REUSE=1 TL_FORMATION_REUSE=1 TL_COMPILED_REUSE=1 TL_JIT_TIMING=1
TL_V17_SCORE_REUSE=1 bash recovery/wu05_run.sh wu07_candidate
```

The opt-in WU07 flag requires the complete WU06 rolling-delivery state reuse path. Set TL_V17_SCORE_VERIFY=1 for direct exact per-product and packet verification (not a performance timing). Without TL_V17_SCORE_REUSE, the WU06 path is unchanged. Both flags are part of the run restart scope. The first-run compiler cache is WU06's matched verified cache; this change does not rely on startup savings. Full qualification uses the original 30,000 contiguous August Coinexx ticks and protected receipt comparator; not a trading-performance training sample. Initial and repeated WU06 controls use the exact same flags except WU07.

## Numerical and specialist qualification

512 raw native score packets with signed-zero/subnormal fixtures, 3,584 independent batched products tested directly; 446 full V17 static packets across nine frozen folds (including reused mutable caller buffers and a multirow fallback). Totals 14,700 independent matrix outputs and 46,200 exact score fields checked; full static packets also compared against original frozen arithmetic. Unqualified layout falls back. The isolated full V17 callback benchmark across eight active frozen folds tested 768 events per arm, alternated AB/BA four times, and compared all full packets for exact parity before timing. Median throughput improvement is 155.18% (2.55×), with per-pair speedups 172.60%, 154.32%, 156.04%, 104.30%. This isolates V17 only; it is not end-to-end trading bot throughput. See recovery/wu07_microbench.json and recovery/wu07_fixture.log.


## Protected replay performance

| Run | Processing seconds | Complete quotes/sec | Engine tail quotes/sec (125 to 30k) |
|---|---:|---:|---:|
| wu07_control | 67.974 | 441.35 | 606.25 |
| wu07_candidate | 59.680 | 502.68 | 742.88 |
| wu07_control_repeat | 66.272 | 452.68 | 626.88 |

Conservative gain vs faster control: 11.05% complete processing and 18.51% post-startup engine throughput. Engineering approval: True. All four runs had six qualified WU06 cache hits and no misses. All 267 opportunities and 41 settled trades, 17 native arrays, 1660 menu fields, 85 Early Exit fields, 87015 evidence records, 870 lane packets, 225 frontiers and 3685 account records were byte-exact. Direct protected oracle: 82,740 independent matrix products and 260,040 score fields checked; no fallback. The preceding saved WU06 journal and native arrays exactly match the restored WU06 control.

Across 11,820 independent side/schedule packets, 70,920 Python matrix dispatches were removed (all mathematical products retained), 141,840 duplicate state-invariant multiplications and 177,300 offset subtractions avoided, and 82,740 state product/difference pairs reused between the two original state scores. No loss in precision.

Follow-on target: original V15 independent global/actual/perfect scoring (the existing coop_compute.fast.py singleton static adapter, 2,956 calls in the previous profiling run), regime scoring, and the remaining report compression/transport cost. Use sustained-path profiling with no startup compilation attribution before choosing the highest-value next packet. No nine-month or live claim.

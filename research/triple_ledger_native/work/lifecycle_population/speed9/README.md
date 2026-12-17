# Speed9 native stage and inverse geometry candidate
Parent: `57e799278188a77e6c0db6030f6d6f427116826e` (Speed8).
Only new files; incumbent runner, model weights, training, source clock, entry authority, and native account lifecycle remain unchanged.

* V19 and V20: exact native routing for both schedules, every original policy arm, and original stage state; all frozen predictions, evidence, model geometry and gates stay on the original source implementation.
* The actual V20 R132 receiver is attached at initialization, in addition to the original callback owner.
* V21: pack original output directly; preserve the installed WU10 frozen mean and forest acceleration, and compare the full packet independently.
* R99: bounded 32 MiB inverse geometry cache. Same dtype, shape, strides, regularization and exact X bytes; no fitted weight or labels shared; original solver on misses. No approximate rank updates.
* O3: alternative native engine with no fast-math or fused floating-point contraction, separate filename. No production promotion implied.
* Source pins, ABI shapes, chronological state and stage packet comparator fail closed.

## Reproduce
From restored full parent workspace (including existing pinned data and dependencies), use standard Python with assertions enabled:
```bash
bash work/lifecycle_population/speed9/build.sh
python work/lifecycle_population/speed9/build_o3.py
python work/lifecycle_population/speed9/test_stage_exact.py
TL_V5_TAIL_EXPERIMENT=1 TL_SPEED9_STAGE_PARITY=1 TL_SPEED9_GEOMETRY_PARITY=1 \
  bash work/lifecycle_population/speed9/launch_o3.sh january /absolute/new/qualification --prefix 30000
TL_V5_TAIL_EXPERIMENT=1 \
  python work/lifecycle_population/speed9/bench.py
```
The bench script expects new output directories; keep prior evidence, do not overwrite. Warm rate excludes the first 1025 quotes and uses exact checkpoint differences. The 30k prefix is engineering QC only, not a trading-development population sample. The candidate launcher intentionally does not expose protected-month execution yet.

## Next work
Broader native V17/V18 feature/inference migration, resident complete stage graph, causal maturity-aware incremental model state, memory locality/SIMD and full native checkpoint continuation. Validate per-stage packets and model state before promotion. Avoid independent chronological month splitting because it would change learned history. Retain Speed8 as rollback reference. The 30k quotes/sec objective is aspirational; no extrapolation of short-prefix throughput to full nine months is guaranteed.

# Speed10 additive native feature and frozen numerical dispatch
Parent: Speed9 commit 3088605f1b3d3ea6696addd6aa27be5011174a43. No incumbent code changed.

- V17: ordered BUY/SELL structural and HTF regime interaction vectors constructed in native C++; exact NumPy tanh, cosine and BLAS random-feature expressions retained. Source prediction functions and every mode-specific head remain unchanged. Non-single-row calls use inherited Speed9 dispatch.
- V18: exact six context/cohort keys native, with original online cohort, probe, and reservation state unchanged. Unsupported domain falls back.
- Frozen sklearn: only matching dense fitted Ridge, LogisticRegression, MiniBatchKMeans and V7 Euclidean distance calls bypass redundant generic validation; same source products, native numerical routines and model values; unsupported contexts fall back.
- R99/R61: original positive-definite LAPACK factor/solve path and bounded geometry/inverse caches; no approximate updates, targets or weights shared. Ill-conditioned/unsupported input uses the original path. Note geometry factor cache hit count is an engineering observation, not an assumed gain; inverse hit count is separately observed.
- Preserve all prior Speed9 routes, learning, calibration, native clocks and downstream lifecycle. No fast-math. 
- Warm-only profiler isolates post-initialization workload, although later first-call JIT may remain in the interval.

## Reproduction
Restore full parent workspace and pinned dependencies. Standard Python, assertions enabled:
```bash
bash work/lifecycle_population/speed10/build.sh
python work/lifecycle_population/speed10/test_features.py
TL_V5_TAIL_EXPERIMENT=1 TL_SPEED10_FEATURE_PARITY=1 TL_SPEED10_DISPATCH_PARITY=1 TL_SPEED10_FACTOR_PARITY=1 \
 bash work/lifecycle_population/speed10/launch.sh january /absolute/new/qualification --prefix 30000
python work/lifecycle_population/speed10/bench.py
```
The 30k real-quote prefix is computation QC, not model training or nine-month population performance. Use new output paths. The complete native execution state is still process-resident; do not claim checkpoint resume. The parent is unchanged and can be selected by its launcher.

## Status
All nine model-bank standalone geometry tests and a real 30k integrated parity run completed. Native feature and sklearn predictions, weight/inverse computations and settlement journal were compared exactly. See accompanying benchmark evidence for measured throughput.

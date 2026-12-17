# Exact compute acceleration (2026-12-17)
Additive optimization of the existing Coinexx chronological January lifecycle
adapter. This is not a new predictor, new market data or a trade policy change.
Source authority, all received lookback data, book-specific BUY/SELL roles and
the original inherited hold/exit path remain unchanged. The optional January
adapter flag is off by default; the protected later-month runner has not yet
been qualified with this delta.

- Native R99 branch cache stores the closed routing topology; each book's
  original cash, unknown count, teacher readiness and score are evaluated at
  every cutoff. Cache reset on changed input prefix; fallback for nonstandard
  chronology. Exact original ascending action-key accumulation.
- Shared seven-state R99 residual solve: reuse only the state-independent
  normal equation. All seven separate products retain original dtypes,
  order and coefficients. Bounded per-origin fit cache hits only for
  byte-identical matured X/Y and regularization; no old training example
  discarded, no model reused across fold instantiation.
- V16 native requested teacher row: retain prior chronological reservation
  clocks, evaluate the original fixed and policy comparisons for the row
  actually consumed by the original teach callback. Original full branch
  function remains available and _source_direct still receives its full inputs.
- Dense frozen StandardScaler and native pointer-view dispatch: exact original
  algebra for the supported input domain, original library fallback otherwise.

## Build and engineering qualification
From the canonical project root with its original restored model weights and
dependencies:
```bash
cd work/lifecycle_population/speed
bash build.sh
OPENBLAS_NUM_THREADS=1 python test_book_counter.py
OPENBLAS_NUM_THREADS=1 python test_adviser.py
OPENBLAS_NUM_THREADS=1 python test_prior_cache.py
OPENBLAS_NUM_THREADS=1 python test_v16_exact.py
OPENBLAS_NUM_THREADS=1 python test_dispatch.py
cd ../../..
# Original command, now with opt-in level 2. Default remains original path.
TL_EXACT_SPEED=2 bash work/lifecycle_population/run_coinexx_january.sh /path/to/new-output
```
Level 1 enables R99/R61 acceleration only. Level 2 adds V16 teacher-row and
dispatch optimizations. Build uses no fast-math or contraction. Optional
TL_BRANCH_PARITY=1, TL_V16_ROW_PARITY=1, TL_SCALER_PARITY=1 compare live
outputs with original execution, at extra cost; these switches are for QC.

Engineering differential tests covered all three native book roles, delayed
teacher maturation, separate directions and changing fitting data.
A 80,000-quote reference/level-1 comparison matched every settled-trade
byte and all receipt fields except elapsed time; level 1 had no measured
aggregate wall-clock gain. Level 2 matched the reference settlement prefix
and account checkpoint at 33,793 original quotes. Time improved modestly;
full nine-month throughput has not been established. No shorter quote
population is substituted for the requested grading population. No claim of
walk-forward deployment qualification. Full adaptive cross-month handoff,
long-run storage and native state serialization remain distinct open work.
Performance receipts and settlements stay in Google Drive, not GitHub.

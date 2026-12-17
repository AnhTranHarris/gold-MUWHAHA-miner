# Speed7 — maturity-aware V5 and native local target reuse

Engineering objective: eliminate redundant computation while preserving the full inherited Triple Ledger system, its cooperative adaptive intelligence, original label-release logic, exact model arithmetic, BUY/SELL separation and all downstream mechanisms. This is an opt-in acceleration candidate, not a trading strategy modification.

## 1. Maturity-aware adaptive history
The earlier WU03 incremental V5 `Online` compared all historical fields, including outcomes not yet consumed by the original 32-second release loop. Ordinary publication of these pending labels could unnecessarily reset and chronologically replay the entire historical learning state. Speed7 splits **immutable** inputs (prediction, fill time, decision time, group) from **mutable** labels (validity/outcome). The latter are checked only through the source learner's actual consumed index `j`. Any changed consumed label, immutable prefix, or reverted chronology resets and replays. The latest row and releases it triggers are speculative, on original scratch state. No release time, observation, lookback, coefficient, state update, or authority is removed. Runtime reuses the existing original AST-extracted Numba step functions verbatim. The global last-row-only return is scoped to Speed6's current-packet function; the original full-history callable is restored unchanged.

## 2. Native C++ target change detection
The local authority recomputed the original nonlinear target function over all prior outcome rows every call. Speed7 uses a native C++ exact byte comparator to find changed intervals, including the actual strided 10-of-12-int native label ABI. Only changed/new rows are transformed using the unchanged original NumPy target function. Abundant disjoint edits trigger full recomputation, not truncation. One-row static inference does not evict the historical cache. No target is approximated, omitted, or modified.

## Engineering receipts
- `source_qc.json`: 242 calls per learner, generated stress labels including speculative mutations, consumed revisions and rollback. Exact full and last-only outputs matched original source. Prior committed query work 18,082 per learner, candidate 1,469 (91.9% reduction). Pure Python execution of the original AST is for validation only; it is not a native runtime timing claim.
- `coinexx_clock_qc.json`: 640 genuine archived offer clocks checked against the original Coinexx January, February, June and July tapes, generated causal probabilities and labels. All 257,600 compared values matched. Across both learners, 61,299 prior committed query iterations vs 1,272 candidate (97.9% less; no needless resets for this normal publication pattern).
- `target_qc.json`: original V5 local target transform and C++ scanner; 65,063,160 target values exactly matched. At 100,000 rows, 100 incremental queries transformed only 108 edited rows vs 10,000,000 row transformations; isolated wall time measured 12.75x faster. This includes native change detection and exact transform, not the whole trading engine.
- `cooperation_qc.json`: original frozen V5 banks with Speed6 plus Speed7; 400 complete 492-field packets (196,800 values) exactly matched, half full-shape and half experimental tail mode.
- Both original January and protected-month source-pinned launcher patches compiled. Original source and existing launchers remain unchanged. No complete native settlement journal parity or Jan–Sep report has been run for this candidate. The host did not have the full preserved native runner dependencies; the source arithmetic tests used its unjitted AST rather than substitute formulas.

## Reproduce
From `research/triple_ledger_native`, with original source/tapes and prerequisites available:
```sh
bash work/lifecycle_population/speed7/build.sh
OPENBLAS_NUM_THREADS=1 python work/lifecycle_population/speed7/test_maturity.py work/runtime/triple_ledger_cumulative/original_v5
OPENBLAS_NUM_THREADS=1 python work/lifecycle_population/speed7/test_targets.py work/runtime/triple_ledger_cumulative/original_v5
OPENBLAS_NUM_THREADS=1 python work/lifecycle_population/speed7/test_coinexx_clocks.py work
OPENBLAS_NUM_THREADS=1 python work/lifecycle_population/speed7/test_cooperation.py work/runtime/triple_ledger_cumulative/original_v5
# Full parent runtime needed; paired engineering native journal qualification first:
TL_SPEED7_PARITY=1 TL_SPEED6_PARITY=1 bash work/lifecycle_population/speed7/launch.sh january /new/speed7-qc --prefix 12000
```
The launcher pins both Speed6 source files and both original runners and records the new binaries, sources and parity flag in the restart contract. Existing baseline and Speed6 checkpoints remain unmodified. A new Speed7 run needs its own witness. No data duplication or full tick export. Host resets still require durable computing and genuine whole-native-state persistence; these optimizations do not serialize the entire state.

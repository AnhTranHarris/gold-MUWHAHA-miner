# Exact compute acceleration, January qualification (2026-12-17)

This candidate changes execution cost, not trading authority, model equations,
lookbacks, training targets, exits, or the strategy's time order. It builds
on the pinned level-2 acceleration. The default baseline is unchanged.

Build both native extensions after restoring the original pinned source/runtime:
```bash
bash work/lifecycle_population/speed/build.sh
bash work/lifecycle_population/speed3/build.sh
python work/lifecycle_population/speed3/test_static_exact.py
python work/lifecycle_population/tests/test_speed3_restart.py
```

Use the existing Coinexx tape in its entirety (no prefix argument):
```bash
TL_EXACT_SPEED=3 work/lifecycle_population/run_coinexx_january.sh /path/to/new-january-output
```

* V10 native chronological density uses the original short/long timestamps
  and conditional one-row projection. Original full API remains available.
* V10/V17 reuse unchanged basis/score calculations in the same evaluation.
* V5 emits the actually consumed final 492-column packet while all matured
  online intelligence and original model input shapes remain intact.
* V18 evaluates the original fixed/probe direction arms in C++; unsupported
  input representations use the original function. No approximate math.
* Optional `TL_SPEED3_PARITY=1` compares original source arithmetic.
* Optional `TL_PARALLEL_SPECIALISTS=1 TL_SPECIALIST_WORKERS=3` groups the
  existing January R99 book/direction forecasts; publication order and
  maturation are unchanged. The default minimum is 256 offers, configurable
  via `TL_PARALLEL_MIN_OFFERS`. Test with threshold 0 to exercise all groups.
* Optional `TL_FROZEN_MEMO=/local/path/cache.sqlite` caches only exact
  V6/V7/V8 frozen inference. The default logical payload limit is 256 MiB;
  filesystem storage includes SQLite overhead. This is not raw quote
  storage or a serialized native heap. Do not distribute the memo database.
  On restart, invoke the same pinned runner, flags, chunk and input, with
  `--verify-restart-from /path/to/old-output` and a **new output directory**.
  The original chronological stream and mutable state are reconstructed.
  The previous committed frontier must match all witnesses, including every
  settled trade. Only frozen outputs can be reused. Restart cache is not
  the default because the QC did not show an elapsed-time improvement.

Engineering results are separate from strategy grading. The 80,000-quote
candidate (V10/V17/V5) reproduced every settled trade and receipt value
except elapsed time. The subsequent 33,793-quote candidate including V18,
parallel specialists and memoization reproduced its original prefix, and
a restarted run verified the same frontier. Monthly performance is not
inferred from these engineering prefixes. The original protected February
through September path and true cross-month learner handoff are NOT yet
qualified for this new acceleration. No native heap serialization or
claim of a completed nine-month report.

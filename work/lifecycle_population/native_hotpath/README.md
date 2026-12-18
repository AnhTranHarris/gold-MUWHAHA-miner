# Native hotpath engineering — 2026-12-17

Additive experimental overlay on the complete inherited Triple Ledger runtime,
parent 66e453a1956872c28f05e9d72baf4850cec20d17. No model refit, trade
rule/authority adjustment, quote sampling in the operational path, or altered
causal availability. Do not change the canonical launcher merely because
redundant operations were removed. Keep the prior accepted branch available.
The scope is January engineering prefixes on original Coinexx tape, not a
January–September baseline or demo validation.

## Passes
- Deadline stage: monotonically ordered primary maturity cursors in V14–17;
  stop scanning unready branch tails in those stages and V18/V19. Preserve
  primary/branch ordering, per-origin readiness times, month reset, and
  exact teacher calls.
- Hotpath stage: additional V12/V13 ordered release checks; V19/V20 current
  decision-quote geometry reused only within that quote, leaving unique
  origin features intact; empty admissions in V19–21 skipped; V17/V21
  pass through exactly matching coordinates from upstream with the original
  calculation as fallback. Python packing extension, exact per-side V14
  feature matrix and V14/15 separate target labels, cached immutable V19
  calibration rows, V20 concatenate in both stage owners. No approximation.
- Parent native CPU sampling at 2 ms (after initial block) reveals Python
  interpreter and NumPy C extension dominate sampled CPU. Trace/cProfile
  figures are diagnostic only and are not comparable to uninstrumented
  wall-clock runs.

## Build and engineering replay
From the recovered cumulative checkpoint, in lifecycle_population:
```sh
python native_hotpath/build.py
TL_HOTPATH_GEOMETRY=1 python native_hotpath/build.py
g++ -std=c++17 -O2 -fPIC -shared -fno-fast-math -ffp-contract=off native_hotpath/packing.cpp -o native_hotpath/packing.so
bash coop_compute/launch.sh january "$PWD/native_hotpath/parent100k" --prefix 100000
TL_HOTPATH_STAGE=deadlines bash native_hotpath/launch.sh january "$PWD/native_hotpath/deadlines100k" --prefix 100000
TL_HOTPATH_STAGE=hotpath bash native_hotpath/launch.sh january "$PWD/native_hotpath/hotpath100k" --prefix 100000
python native_hotpath/qualify.py
```
The raw tape is referenced, not copied into these artifacts. Build regenerates
an isolated symlink overlay, not the parent. Use fresh output directories.
The January-only guard is intentionally inherited; this is not deployment.
Thirty-thousand-quote traces compare byte hashes/call counts, not wall-clock
times. Frozen bundle fixture and synthetic deadline stress tests supplement
rather than replace chronological tape replay. See qualification.json for
the actual results. Preserve both candidates for further engineering,
but promote only after a reproducible speed gain and behavior parity.

## Measured disposition
The 100k uninstrumented paired run produced identical trade records and
decision/learning receipts except elapsed and additive counters. Both candidate
stages were slower on this host (single observations), so **neither is promoted**.
The previous accepted runner remains the reference. Deadline stress checks
reduced number of loop examinations, not overall runtime; those timings are
synthetic and not representative of market replay. The next candidate should
target bulk native execution of the existing Python single-row model dispatch
and feature packing, after isolating conversion costs and preserving exact
per-source arithmetic and BUY/SELL separation.

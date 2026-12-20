# V6–V8 finite adaptive native source plane
Research candidate, not promoted. Authenticated parent commit
`4970d51b28b461835865402e7759e82b183da79b`; parent Drive archive
`1bN65EazDJHr8riEXA3xIGeyTJWJ3C56f`, SHA-256
`02f14d9baa81b9894a127d7da4ed196ac314d588264267d08ab9a24d3bc0fd0d`.

## Exact scope and inherited intelligence
* Preserve all 16 V6, 24 V7, and 24 V8 decision routes, native/static heads,
  BUY/SELL channels, separate narrow/broad heads, actual/virtual residuals,
  expertise, context and opportunity thresholds, and independent reservation
  slots. 35 adaptive route states remain independent (6 fixed V6, 7 streaming
  V6, 14 V7, 4 V8 router, 4 V8 expert).
* One compact derived evidence packet per accepted source event (704 bytes),
  not a copy per route. Store only sufficient coordinates/gradients, groups,
  selected sides, expert advice mask and transforms of the matured teacher.
  The temporary unresolved packet is 824 bytes; expire at 120s, normal due
  time 32s. Store no mature raw quote tape or historical trade path in this
  policy plane. Source fill age exactly 3,600,000 ms expires direct statistical
  contributions before use on each source decision/commit. Deques pop consumed
  events rather than shifting a retained vector or reconstructing prefixes.
* Additive contextual books keep original 30-minute, 6-hour and 2-hour
  decay formulas **within** the one-hour hard support; subtract precisely
  the aged impulse at expiry, reset an empty cell to exact zero. No unbounded
  tail. Half-life is not an authorization to retain older evidence.
* V6 nonlinear recursive AdaGrad originally embedded prior fitted state in new
  gradients. Replace with finite residual moments against the frozen head:
  separate actual BUY/SELL hit and cash gradients plus virtual best-direction
  gradient, original step rates and per-coordinate clipping, shared compact
  feature factors, additive first moment and 0.003 second moment, clipped
  preconditioned correction. This deliberately replaces the old recursive
  .99998/.997 updates with a uniform finite-support residual moment estimator;
  it is **not** behavior-equivalent and requires walk-forward grading.
* Retain the same frozen inference/model selection, but adaptive V6/V7 state
  is no longer wiped by month changes (one chronological bank). V8 frozen
  month policy modes remain unchanged. Only authorized model family 9 can run
  the tested full configuration. Do not backdate an unavailable trained model.
* Commit from the original issued policy sides, adjusting reservations for
  actual next-quote latency without re-scoring historical rows. V8 teacher
  advice derives from already-issued static predictions. Never promote a
  rejected proposal retrospectively. Maturity checks require that the label's
  quote ordinal has been received at the eligible event; delayed evidence
  waits until observed, beyond 120 seconds discard. Zero historical replay
  fallback: historical reference functions removed from the connected owner,
  and no dependency on original V6/V7 prefix-policy/V8 router/expert libraries
  in its shared object. An impossible chronology or reservation fails closed.
* Same narrow inherited transactional current/preceding-quote preview:
  speculative changed aggregate cells and queue positions rolled back only
  for an authorized view; no arbitrary history reconstruction. Exact teacher
  expiry does not imply total independence of decisions from indirect earlier
  decisions. No background expiry timer when no source event occurs: expiry
  is enforced before the next source query or commit.
* No calibration/fit, no disabling downstream mechanisms, no synthetic
  schedule. Prior V5/R62/V13 bounded adaptation, 120s rolling ledgers and
  R03 controls remain. Frame/Probe research spools, other older specialists,
  Python static inference and model authorization are separate remaining
  work. The full system is not yet certified to fit the target resources.

## Build and reproduce
Restore the pinned parent inputs and dependencies per top-level README.
Run from the checkpoint root:
```bash
python lineage/source_heads/build_finite678.py /protected/runtime /fresh/stage
cp /fresh/stage/engine_aovl_native_retention.so candidate/engine_aovl_historical_independence.so
# Standalone independent direct-sum/policy boundary tests:
cd lineage/v6_v8_finite
g++ -std=c++17 -O2 -ffp-contract=off test_finite.cpp -o /tmp/tl_finite678_test
/tmp/tl_finite678_test
g++ -std=c++17 -O2 -ffp-contract=off test_all_policies.cpp -o /tmp/tl_finite678_all
/tmp/tl_finite678_all
```
The shipped binary and generated source are paired; after editing/rebuilding,
refresh the manifest only after validating source and binary, never bypass
input hashes. `build_finite678.py` invokes the original V5 delta generator and
then `patch_owner.py`. The archived parent source and binary are rollback
references, not alternative live fallback paths.
Use the top-level restore runner in a fresh work directory with
`--offset 5015135 --n 90000 --chunk 997`, and
`--offset 6000000 --n 60000 --chunk 997`. The 90k check uses
`--chunk 317 --check`; it is deliberately slower and not a speed grade.
The first attempted owner startup rejected the inherited bootstrap before
the compatibility flag was set. Build correction enforces cooperative binding
already during bootstrap, not the historical replay flag. Failure log retained.

See receipts/v6_v8_finite_receipt.json for actual measured execution, hashes,
differences, static-feature checks and independent numerical tests. September
research slices only; no full population, MT5 deployment, realistic slippage
certification or profitability approval.

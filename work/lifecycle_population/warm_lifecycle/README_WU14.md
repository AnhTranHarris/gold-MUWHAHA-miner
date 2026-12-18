# WU14 — Bounded cooperative matured trajectory witnesses

Additive native C++ engineering extension to approved WU13. Each recipient
retains its original BUY/SELL intelligence, feature and inference logic,
admission, independent learned state, and maturity rules. The shared service
holds only deterministic received-quote mathematical results, not models,
predictions, project historical trade records or learner state.

## Exact reuse

- V12, V13 (including its separately gated neighbors), V14, V15 and V17
  request the same original direction-specific 30-second peak/gap witness.
  V19's distinct raw (unclamped) directional extrema, early 1-second and
  5-second price movements, chronological settlement, and V20/V21
  dependencies are preserved. V12's original first passage, partial
  horizons, duration and adverse excursion labels still run in full.
- A received-source owner maintains a small map of completed witnesses
  keyed by fill identity, and lazily constructs independent 32-quote
  integer extrema/gap summaries for overlapping complete paths. Price
  extrema are translated into original cost-adjusted BUY/SELL results;
  the first strictly post-30s quote contributes only its original gap test.
- Neither a completed-witness hit nor a block summary can supply a label to
  an earlier prefix. Each original caller's own time gate and received view
  are respected; incomplete, expired, foreign or unsupported queries use
  the original computation. Rewind clears the cache. The C++ scope is
  instance/owner isolated and does not share across separate source tapes.
- Each map expires at 120,000 ms and is independently capped at 4,096
  records. This is computational reuse, not an extension of operational
  ledger history. No quote tape is duplicated or retained in the cache.
- Direct diagnostics compare original values on every shared result;
  randomized fixtures also cover cache-only and combined modes, equal
  timestamps, price movement, gaps, incomplete and earlier prefixes,
  source isolation, exact expiry, pressure/eviction and recomputation.
- No rounding, fit, execution policy change, or new decision authority.

The diagnostic benchmark demonstrated 21,828 exact mature-witness results,
13,454 same-fill witness hits, and 19,235 overlapping block hits. Common
trajectory quote inspections fell from 2,348,979 to 297,105 (87.35% reduction
in this specific calculation; not an 87.35% whole-engine speed increase).
The highest stores held 162 witnesses and 23 block summaries in the tested
path; no cached query was older than 42,045 ms. WU13 dependency receipt,
protected execution results, native evidence and downstream research
delivery all matched exactly. See QC_20261218_WU14.json for the final timing
gate and whether approval was granted.

## Reproduce

Restore the preceding archive chain. Build the isolated native candidate:
```bash
python work/lifecycle_population/warm_lifecycle/build_matured_witness.py
W=work/lifecycle_population/warm_lifecycle
g++ -O2 -std=c++17 -I"$W/native_overlay_wu14" "$W/test_matured_witness.cpp" -o /tmp/tl_witness_fixture
/tmp/tl_witness_fixture
bash recovery/wu14_bench.sh wu14_control 0 0 1
bash recovery/wu14_bench.sh wu14_verify 1 1 1
bash recovery/wu14_bench.sh wu14_candidate 1 0 1
bash recovery/wu14_bench.sh wu14_candidate_repeat 1 0 1
bash recovery/wu14_bench.sh wu14_control_repeat 0 0 1
python recovery/wu14_finalize.py
```
TL_WITNESS=1 selects WU14 (requires approved WU13 dependency groups).
TL_WITNESS_VERIFY=1 enables original-result comparison, and
TL_WITNESS_BLOCKS=0 selects cache-only research mode. WU13 remains
available with TL_WITNESS=0. The fixed 30,000 August Coinexx quotes are a
matched engineering qualification sample, not full-population trading
performance or live walk-forward validation.

## Next targeted mathematical opportunity

The active V12 label_received and V18 labels still independently walk
matured cash paths for first positive and first +20, running peak and
preceding trough. V12 additionally computes dwell time and partial horizon
peaks; V18 additionally computes occurrence counts, time to peak and its
own six horizon semantics. Evaluate a shared received path accumulator
that produces both exact specialist-specific formats without merging
labels, changing time gates or recomputing the entire path. Measure the
actual overlap before adopting it. No claim of a speed gain yet.

## Approval

WU14 passed both contemporaneous WU13 timing comparisons, exact native and
downstream outputs, and direct witness verification. Select the qualified
configuration with `bash recovery/run_approved_wu14.sh` followed by the
original monthly runner arguments. For rollback use
`TL_WITNESS=0 bash recovery/run_approved_wu13.sh`. The general launcher
defaults are unchanged, and no population run is implicitly started.

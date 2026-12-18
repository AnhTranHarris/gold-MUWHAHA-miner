# Shared computational work without sharing trading intelligence — 2026-12-18

Research candidate based on approved V5/V7 commit
`0b89722b7452b6c499f5a9fb5fc5a83253463f82`.
Restored the two approved recovery archives and previous unpromoted
research delta; checksums verified. The accepted January runner was not
edited. No new model fitting, future quote authority, account settings,
direction weights or raw tick data were introduced.

## Narrow integration finding

The accepted January speed runner's `run_coinexx_january.py` explicitly invokes
`configure_hold(None,None,None,None,0)`, in contrast to the connected
`hold_wu03/run.py` setup. January HFT07/HFT09 frozen model files do not exist
in the original archive: the first prior-month-fitted banks are February.
Do not give January February coefficients. The accepted speed results
are entry-dominant and cannot be represented as whole-system downstream
performance. The connected August research fixture is a distinct older
runtime/engine and account setup. We do not quietly substitute it for the
approved entry runtime, or claim the discrepancy is repaired.

## Changes

- Shared frozen source packets for identical HFT07/HFT09 requests at the
  same received quote, fill identity, direction, family and model bank.
  An explicit common quote/prefix owner and identical complete frozen
  coefficient arrays are required. Actual and corrective observers retain
  their own callbacks, counters, independent native adaptive decisions and
  settlements. Packets are immutable and expire at the next quote.
- HFT07 value and persistence heads retain all original prediction and
  calibration calls, but use the same original design matrix when z, teacher
  array and kind are identical within one synchronous forecast or menu call.
  No learned state or output is merged.
- C++ HFT01 tail-only extractor: retain the entire original causal state
  transition loop and lookback, including directional extrema, swing, EMA,
  and movement history. Emit only final 96-column geometry when the
  original single-anchor consumer reads only that row. All forecasts and
  full virtual path menus retain original math. No labels are requested.
- Independent entry candidate V18: fuse two static schedules' six original
  frozen and five original probe threshold arms into a native packet,
  compute all three composite arrays for each schedule in their original
  FP32 order, and reuse only invariant coefficient terms. Original
  V18 features, neural heads, keys, maturation/learning, per-schedule
  cohorts, original adaptive route calls and record payload remain.
  No C++ fast math or FMA contraction.

## Evidence

Recorded February/August event identities are stimuli only; the fixture
recomputes each packet from the original received quote prefix using the
original model. No archived predictions or future quotes are replayed
as decisions. Full connected replay and same-window entry benchmark are
separate qualifications. See fixture.json and v18_fixture.json.

### Measured results and disposition

The two real event fixtures covered 9,789 individual HFT07/HFT09 requests
(6,877 February and 2,912 August; 32 HFT09 events). Every output packet
matched exactly. 4,008 duplicate complete forecasts, 5,761 duplicate
design calculations and 524,642 unnecessary earlier feature packs were
eliminated in those stimuli. Isolated forecast elapsed 9.835 s -> 4.802 s
(2.05x); 1,080 tail geometry boundary/direction checks exact.

Actual connected 30k August reference/candidate replay:
- 267 offers, 41 admitted entries, 13,670 lifecycle menu deliveries, all
  17 output-array fields and 60 fields in three virtual menu blocks exactly
  equal; stable full receipt equal. The actual and corrective callbacks
  were invoked 450 times each; 450 redundant complete predictions avoided.
  The existing PLERCI protection cache handled 374 requests with 187
  actual source forecast calculations; left unchanged.
- Reference 135.148 s (221.98 quotes/s), candidate 143.761 s (208.68 quotes/s).
  Single paired comparison, not proof that the candidate caused the entire
  slowdown. Do not promote it as a whole-system acceleration.

Current approved entry-dominant random 30k January window:
- 2,000 independent V18 packet fixture cases exact; 3,136 actual full static
  packets validated against original calculations; all 85,007 callback digests
  and actual trade bytes exact.
- Serial A/B/B/A timing after first 1,025 quotes: approved 1,711.70 wall
  quotes/s vs V18 candidate 1,681.05 (-1.79%); process CPU quotes/s 1,715.62
  vs 1,685.78. Whole launch average 37.783 s vs 37.527 s (0.68%).
  Neither experiment is promoted as an overall acceleration. Previous
  approved V5/V7 launcher is unchanged. Actual same-turn throughput
  measurements should not be compared directly to a different host run.

## Reproduction and next specific task

```bash
python verify_pins.py
python build_tail.py
g++ -O2 -fno-fast-math -ffp-contract=off -std=c++17 -shared -fPIC v18_packet.cpp -o v18_packet.so
python test_shared_hold.py
python test_v18_packet.py
bash connected_benchmark.sh
python run_entry_bench.py
python qualify.py
```

Use fresh output directories and the pinned parent runtime and tape.
The compact research delta contains checksums and receipts, not a duplicate
raw quote dataset. The distinct newer protected-month runner exists at
`run_coinexx_protected_month.py` but the reset recovery did not restore the
`hold_wu04`, `hold_wu05` and `engine_protected_population.so` dependencies.
Recover those specific dependencies and qualify the approved acceleration
stack with the actual downstream lifecycle on a causal warm month. Do
not fit January on future months. Then profile the full connected main
engine; only promote exact changes with a reproducible end-to-end gain.

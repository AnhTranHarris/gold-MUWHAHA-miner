# WU15 — Shared native V12 / V18 matured trajectory accumulator

An additive, source-preserving engineering candidate against approved WU14.
The native per-owner accumulator derives both distinct original formats
from one completed-fill path, without merging the learners or decision
authorities.

- Common exact per-quote executable bid/ask cash differences, first
  positive and +20 passages, extrema, trough preceding a strict peak,
  peak timestamp, and chronological path traversal.
- V12 retains the -100000 floor, 30001 sentinel, 5s/15s peaks, positive
  dwell time and adverse excursion before its own strictly improved peak.
  V18 retains INT32_MIN raw peak domain, 31000 sentinel, the six original
  horizons, its original float conversions, peak timing, positive
  observation ratio and trough. A V18 invalid label still returns zeros
  through its original gate. V12's original g.valid/peak witness stays
  intact (WU14); both original consistency checks remain.
- Native packet identity is the absolute received fill in its own owner.
  First strictly post-horizon quote must exist in the caller's prefix;
  post-window prices never enter targets. Original per-specialist time,
  eligibility, teacher and counterfactual rules are unchanged. Incomplete,
  expired, foreign or unsupported queries use original equations.
- Physically expires prior to the 120s window and caps at 4096 entries,
  clears on rewind, keeps no raw quote history, and uses no decimal
  rounding. Only common mature mathematical results are shared.
- Both original routines are retained as direct reference comparisons in
  diagnostic mode, including byte-for-byte floating-point target checks.

The restored WU14 control reproduced the prior approved WU14 trades,
17 native arrays and previous dependency/witness counters. The full
diagnostic verified 3392 target packets (1331 V12, 2061 V18), with 882
same-fill reuses and 100596 fewer linear quote visits (377150 -> 276554;
26.67% reduction in this specific path calculation). The WU13 and WU14
cooperation receipts, trade outputs and downstream evidence were exact.
This is not a whole-system 26.67% speed claim. See QC_20261218_WU15.json
for the independent timing gate.

## Reproduce

Restore the predecessor archive chain with its SHA-256 pins. Build a
separate candidate without modifying the original source tree:
```bash
python work/lifecycle_population/warm_lifecycle/build_matured_trajectory.py
W=work/lifecycle_population/warm_lifecycle
g++ -O2 -std=c++17 -I"$W/native_overlay_wu15" "$W/test_matured_trajectory.cpp" -o /tmp/tl_trajectory_fixture
/tmp/tl_trajectory_fixture
bash recovery/wu15_bench.sh wu15_control 0 0
bash recovery/wu15_bench.sh wu15_verify 1 1
bash recovery/wu15_bench.sh wu15_candidate 1 0
```
If the initial speed gate passes, repeat in reverse order:
```bash
bash recovery/wu15_bench.sh wu15_candidate_repeat 1 0
bash recovery/wu15_bench.sh wu15_control_repeat 0 0
python recovery/wu15_finalize.py
```
TL_TRAJECTORY=1 selects the optional WU15 over WU14; TL_TRAJECTORY_VERIFY=1
enables direct native comparison. TL_TRAJECTORY=0 selects WU14.
Qualification uses a fixed 30,000-quote August real Coinexx tape prefix
for engineering parity only; no strategy fit, population report or live
walk-forward test.

## Next focused optimization direction

Same-fill trajectory cooperation is now implemented and directly verified.
The remaining overlapping work occurs across different fills: V12 and V18
use fill-dependent thresholds and repeat chronological cash accumulation
over overlapping sections of the same tape. Investigate native block
summaries with exact extrema/first-peak indices and prefix adverse movement,
plus threshold-query positive counts and duration. Preserve the distinct
horizons and strict 30-second cutoff; use the original algorithm whenever
the block domain does not qualify. Profile before further promotion rather
than treating mathematical savings as wall-clock improvement.

## Selective candidate (WU15B)

The first all-fill candidate was exact but failed its initial wall-clock
throughput gate. Rather than promote it, a second version only builds the
joint packet when V12's original mature grade is valid. V18 first attempts
to receive that same completed-fill packet; a V18-only miss goes directly
through the original V18 loop. Invalid V12 grades go straight through the
original V12 loop. Both are retention of complete original intelligence,
not a disablement of the mechanism. This prevents unnecessary specialist
target construction on fills with no qualifying cooperative recipient.

The real diagnostic replay confirmed:
- 882 valid V12 joint builds and 882 V18 hits; all 882 builds consumed.
- 449 invalid V12 labels and 1179 V18-only paths computed by their own
  original routines, with no omitted learning or labels.
- 1764 shared specialist packets directly verified; all 3392 target
  requests retained and protected engine/ledger/downstream outputs exact.
- 100596 joint linear quote visits + 175958 original fallback visits =
  276554; same 100596 avoided inspections as the first candidate.
- Peak cache occupancy 18 (previous all-fill mode 51); maximum accessed
  age 36458 ms. The physical expiry and capacity guards remain intact.

```bash
python work/lifecycle_population/warm_lifecycle/build_matured_trajectory_selective.py
W=work/lifecycle_population/warm_lifecycle
g++ -O2 -std=c++17 -I"$W/native_overlay_wu15_selective" "$W/test_matured_trajectory_selective.cpp" -o /tmp/tl_selective_fixture
/tmp/tl_selective_fixture
bash recovery/wu15_bench.sh wu15_selective_verify 1 1 wu15_control 1
bash recovery/wu15_bench.sh wu15_selective_candidate 1 0 wu15_control 1
```
TL_TRAJECTORY_SELECTIVE=1 selects the optional selective variant in
addition to TL_TRAJECTORY=1. Qualification is explicit in the QC receipt.

## Qualification decision

Both modes passed direct mathematical and complete protected replay QC.
Neither passed the first full-runtime speed gate: all-fill mode was 1.04%
slower end-to-end (3.26% slower warm); selective mode was 7.40% slower
end-to-end (5.87% slower warm) in the matched engineering tests. These
measurements do not isolate cache cost from host variability, but do not
support speed approval. No further timing pairs were justified. Both
implementations are preserved as exact optional candidates, with WU14
still approved. Set TL_TRAJECTORY=0 for the approved WU14 wrapper:
`TL_TRAJECTORY=0 bash recovery/run_approved_wu14.sh` with original arguments.
Prioritize a focused warm-runtime profile of the highest-cost active
native/Python inference groups before more micro-optimization. Do not
replace or remove the original intelligence for a theoretical gain.

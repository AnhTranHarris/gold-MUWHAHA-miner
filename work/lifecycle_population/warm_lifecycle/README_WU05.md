# WU05 — enforce reuse at the computation boundary, not at the decision boundary

Parent WU04 (commit 4c76311736b5ae4ac3bf68c2bcca7e9adf296d62) remains recoverable. WU05 is explicitly selected by `TL_STATE_REUSE=1`. The candidate runs the same full protected entry, separate BUY/SELL and Actual/Profit/Loss evidence, Advanced Hold, all connected downstream recipients, 120-second native operational windows, bounded report spool, original broker tape, and unchanged policy authority and weights.

## Reuse engineering contract

1. **Event-local geometry**: share only byte-identical, source-pinned, immutable input vectors within a single synchronous market-observation callback. Keep the input owner alive; expire the entire cache at callback completion (including exceptions). Never cache forecasts or action decisions by a vaguely similar feature, time bucket, or market regime. Keep independent BUY/SELL bases, heads, model coefficients, output fields and thresholds. No cross-event or cross-market-clock prediction cache. An unsupported array or source falls back or fails source qualification.
2. **Immutable model configuration**: precompute only functions of frozen source artifacts. Pin owner, month, schedule and source identities; do not carry historical trade records into an operational ledger. Replacement/mutable books use the original formula. Every specialist still consumes its own current causal information and updates its own adaptive/intelligence state.
3. **Empty domains**: skip operations over provably empty input domains only. Non-empty cohorts, independent original model heads and all fallback paths remain intact. No opportunity, side or model is filtered out to gain speed.
4. **Shared transport**: retain independently keyed receipts, native maturity/identity checks and original ledger publication. Borrowed memory is synchronous, not a persistent pointer. Report-only archives never feed decisions. No unbounded memoization.
5. **Qualification**: source pins, direct original oracle comparison, boundary fixtures, byte-exact protected replay, same-host repeat control and measured speed. No rounding or softened tolerances. If speed is inconsistent, retain the preceding engineering control even if the arithmetic is exact.

## Concrete work

- V17: hoist the seven-state design from inside each independent frozen prediction loop. A single C++ call produces all seven state rows from one side of the exact inherited 211-element basis. It reuses three occupancy-gated interaction blocks within that call. The unchanged 269-element original rows enter the original independent matrix multiplications exactly. Both schedules reuse only those already computed input rows. The pinned frozen function is reconstructed and checked at bytecode level before the one loop-invariant edit. The scope is released after each static event. No new persistent cache, no change to model scores.
- V15: evaluate immutable cohort offsets once per frozen month and schedule; retain all 108 groups and both side-specific books. Use the exact native group indexes already calculated by the inherited V15 geometry. Frozen original arrays are marked read-only at installation; a replaced or writable configuration goes through the original formula. The live score is adjusted separately with the original in-place float32 addition and double precision offsets. Adaptive runtime inputs are not frozen. 
- H06R4B: with one observed event, only one of six groups can contain any data. Avoid the other five empty group calls. Original cost and reanchor heads and basis calculations remain separate. Full path and multirow cases still use the original predictor.
- Cold-start compilation: opt-in `TL_JIT_TIMING=1` measures first-use Numba compilation separately; it does not modify the compiler, cache policy, math, or scheduling. Dynamically AST-loaded code intentionally has disk JIT caching disabled in the inherited source. Do not override this without verifying globals, ABI, CPU and source hashes; no unsafe persistent compiler cache is accepted.

## Reproduction

Restore pinned parent and WU05 delta. Compile the native packet:
```bash
g++ -O3 -std=c++17 -fno-fast-math -ffp-contract=off -shared -fPIC work/lifecycle_population/warm_lifecycle/state_packet.cpp -o work/lifecycle_population/warm_lifecycle/_state_packet.so
```
Use the WU04 qualified flags in README_WU04.md; opt-in candidate adds TL_STATE_REUSE=1. Direct source comparison adds TL_STATE_REUSE_VERIFY=1 (not a throughput result). Run the exact same 30,000-quote prefix; use `compare_state_reuse.py CONTROL CANDIDATE` for full output comparison; check no native memory frontier changed. Independent fixtures: `test_state_reuse.py`, `test_hazard_group_reuse.py`. Timings reported separately. Scope remains engineering-only, not a full nine-month baseline or a live walk-forward claim.

## Measured results — serial 30k exact replay

| Run | Processing seconds | Quotes/second |
|---|---:|---:|
| WU04 control A | 75.449 | 397.62 |
| WU05 candidate B | 65.971 | 454.74 |
| WU04 repeat A | 72.177 | 415.64 |

Conservative gain 9.41%. Candidate's post-first-125 checkpoint throughput including terminal reports: 689.08 quotes/sec. This is a warm-tail estimate, not a full-run or deployment claim. Whole-process first-use JIT timing: 13.36s (14 calls), independently observed. One uninstrumented candidate, two same-host controls. Exact full-trade, 17 native array, 1,660 menu field, 85 Early Exit export field, 87,015 research evidence, 870 lane packet, 225 frontier, 3,685 account evidence, full lifecycle and canonical HFT receipt comparison passed against both controls. Existing menu memory peak 1,491,216 bytes of vector payload retained. The verification run compared all 2,955 entire V17 static packets (3,959,700 fields), 41,370 design rows, 5,912 V15 adjustments, 9,104 hazard predictions (282,224 fields). All identical. Independent fixture and profile run passed.

## Follow-on whole-runtime profile

Separate instrumented WU05 profile: 67,843,832 calls; earlier WU04 research profile's WU02-based reference had 84,269,147, a cumulative 19.49% reduction in recorded Python/C extension calls across the successive optimizations, not a speedup measurement or WU05-only claim. The profile has no original V17 statefeat calls in the qualified singleton events; 11,820 input-packet requests, 5,910 actual native packet constructions. H06R4B basis calls dropped from 54,624 to 9,104. Next specific source: V13 form(mask,side) repeated 31,344 times across static basis, schedule inference and incremental routes; reuse its pure formation identity once per identical mask and side, without merging policy decisions. Remaining compiler hot spots are memory_last and allocate_next. Retain exact source arithmetic and explicitly qualify any compiled artifact; do not enable generic JIT caching. WU05 retains opt-in engineering approval; WU04 rollback remains available. No nine-month or live claim.

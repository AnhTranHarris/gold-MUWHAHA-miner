# WU06 — exact formation reuse and compiled-code reuse

Parent WU05 commit 272404e7a1ad91b4d9bf5149d5f7baf1010f5b9c is retained. The inherited full protected lifecycle, rolling 120-second operational ledger boundaries, all policy books and side-specific model heads, independent BUY/SELL predictions, Actual/Maximum Profit/Maximum Loss cooperation, downstream authority and bounded report spool are unchanged. No fitting, changed thresholds, rounding, dropped specialist, skipped opportunity, new historical feature or future quote access. This is an engineering replay, not a new strategy or a nine-month performance report.

## Implementation

- V13: compute the two distinct inherited formation identities once per current singleton event. Native C++ builds the exact original ordered basis for each side, using the original per-side NumPy tanh shape. Each schedule still invokes its own independent predictions and original score formulas. Reuse the local quality and coverage multiplier inside each side/schedule. Avoid operations over proven empty local groups only. Route callbacks reuse the same two pure mask identities across their 12 side queries per event; all route state and independent parent policies remain intact. Multirow input follows the original code.
- V14: share the current 72-element feature tanh between two distinct side-specific bases and the independent shadow-cost basis. Native packing retains exact feature order and each side's signs, interactions and mask. Original independent prediction and shadow-cost weights remain unchanged. Multirow input follows the original code.
- Compiled code: materialize the existing AST-generated R4 memory and V9 routing/allocation/EMA kernels as an importable Numba module; change only cache=True. The source builder and inherited originals are SHA-256 pinned. The generated AST round-trips exactly and the callable signatures/globals/constant contract matches. Independent live verification checks every output and each mutated state array against the original compiled functions. Source-based CPU/ABI/package/version/path/environment fingerprint and file checksums protect reuse. An incomplete or mismatched cache is quarantined and cold compiled; the preserved source path can always run without compiled reuse. The cache contains compiled instructions, not learned or historical market observations. Use only trusted locally generated or checksum-verified recovery artifacts; it is not digitally signed. Run one cache writer at a time; other hosts or versions cold compile. A fresh process always initializes fresh trading state.
- Verification and performance modes are opt-in, independently switchable: TL_FORMATION_REUSE=1, TL_COMPILED_REUSE=1; oracle checks TL_FORMATION_VERIFY=1 TL_COMPILED_VERIFY=1. Previous WU05 flags and launcher remain available without either WU06 flag. The parent runtime runs exactly as before when both flags are absent.

## Reproduction

Restore the pinned parent chain, then apply this delta. Rebuild the C++ library using:
```bash
g++ -O3 -std=c++17 -fno-fast-math -ffp-contract=off -shared -fPIC work/lifecycle_population/warm_lifecycle/formation_packet.cpp -o work/lifecycle_population/warm_lifecycle/_formation_packet.so
python work/lifecycle_population/warm_lifecycle/compile_reuse.py
python work/lifecycle_population/warm_lifecycle/test_formation_reuse.py
```

For full protected engineering comparison, use the WU05 flags/run script, add the two WU06 flags for the candidate, both verify flags for oracle checking, and TL_JIT_TIMING=1 for compile timing. Replay the exact same 30,000 contiguous August quotes and compare with compare_state_reuse.py. No independent chunk resets in a population run. The qualifying cache must be warmed by a prior verified run and must have its manifest; do not include invalid/quarantined cache directories in a restore artifact.

## Evidence

Independent fixtures: all 9 frozen folds, 576 V13 and 576 V14 full static packets (including both side geometries), all 64 V13 low mask patterns plus extreme signed masks, signed zeros/subnormal features, and both multirow fallback paths. Complete protected verification: byte-exact 41 settled trades, 267 opportunities, 17 native arrays, 1,660 menu fields, 85 Early Exit export fields, 87,015 evidence records, 870 lane packets, 225 maturity frontiers, 3,685 account evidence records and lifecycle receipts. Direct JIT oracle checks: 759 memory calls, 17,556 route calls, 5,016 allocation calls, 2,502 EMA calls (25,833 exact calls). Direct static checks: 1,742 V13 and 2,956 V14 packets, 9,396 native side geometry verifications, 3,482 route formation checks. No tolerance applied to arrays.

## Serial throughput qualification

| Run | Processing seconds | Quotes/second | First-use JIT wall seconds |
|---|---:|---:|---:|
| wu06_control | 83.538 | 359.12 | 17.323 |
| wu06_candidate | 65.239 | 459.85 | 7.177 |
| wu06_control_repeat | 67.571 | 443.98 | 12.892 |

Conservative gain versus faster fresh control: 3.57%. Candidate warm-tail processing rate (after quote 125, including terminal reports): 616.02 quotes/sec, not a sustained nine-month claim. Prior-host WU05 was 454.74 quotes/sec; host timing varies. All six targeted signature loads hit verified cache; no target miss. Target first-use compile/load timing 11.280s and 8.387s in the controls, 0.217s in the warm candidate. Candidate exact parity passed against both controls. Engineering approval: True. The first cold compile cannot be avoided, only reused on a compatible environment.

Next measured targets from the prior whole-runtime profile: V17 original independent score expression reuses identical within-side terms across seven states; optimize loop-invariant arithmetic only with exact oracle comparison. Further native packet or report transport work should target actual hot paths, not further reducing policy coverage or historical opportunities.

## Isolated warm cache-only experiment

With formation reuse disabled, exact output parity also passed: 66.202s, 453.16 quotes/sec, post-first-125 rate 600.12 quotes/sec, target JIT/load 0.212s. Combined WU06 vs cache-only observed throughput delta +1.48%. Preferred measured configuration: wu06_candidate, flags TL_STATE_REUSE=1 TL_COMPILED_REUSE=1 TL_FORMATION_REUSE=1, conservative whole-run gain 3.57%. Formation code stays exact and opt-in. The fastest WU05 post-first-125 rate was 652.74 quotes/sec; the WU06 combined rate was 616.02. Do not extrapolate warm startup savings to sustained population throughput. No independent proof of a stable incremental formation throughput gain from these single runs.

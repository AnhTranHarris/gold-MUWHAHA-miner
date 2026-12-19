# WU20 — mature actual-engine profiling and paired causal H06R4B witness

Protected parent WU16, all WU17–19 experimental variants disabled. No change to original entry/hold/exit authority, model weights, thresholds, specialist owner arithmetic, lookback, account protection, or BUY/SELL separation. Diagnostic runner only; **WU16 remains the approved runtime**. No new production optimization is enabled.

## Authentic uninterrupted chronological test

April 2026 Coinexx real quotes: **105,000**, covering 7.38 market-clock hours (2026-04-01T01:00:00.583000+00:00 – 2026-04-01T08:22:36.185000+00:00). Original actual-account and corrective native receivers continue from quote zero; no fabricated fills or synthetic prefix jumps. Initial diagnostic capital $100,000; fixed 0.01 lot and single open position. 2,069 offers and 475 settled simulated trades. Exact chronological block schedule, all original menu, research and terminal reports retained. Complete 105,000-quote engineering run, **not a full month or walk-forward qualification**.

No complete native heap checkpoint was found. Existing component checkpoint and restart witnesses cannot establish full native state without replay. The initial engine state was therefore built causally once, then retained continuously throughout the run.

## Measured phase costs

Whole block boundaries preserved, so nominal 30k windows have slightly different counts. Wall times are inclusive for each disjoint phase; cProfile enabled in windows 0, 2 and 3, not window 1, so these are NOT comparable uninstrumented speed measurements. The original witness and additional bounded comparison are included in the native phase diagnostic cost. First window includes first-use JIT.

| Window | Quotes | Offers | Settled exits | Native pair (s) | Research capture (s) | Menu phase (s) |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 30,109 | 740 | 27 | 54.336 | 3.679 | 3.474 |
| 1 | 30,077 | 637 | 178 | 60.378 | 15.317 | 2.430 |
| 2 | 29,895 | 521 | 197 | 77.122 | 22.157 | 3.073 |
| 3 | 14,918 | 171 | 73 | 33.607 | 6.968 | 1.114 |

The first 30k-quote profile and the 60–90k profile both include cProfile. Activity increases materially; quote-normalized timings alone do not establish historical growth. Independent paired witness timing below controls for the same authentic received frontier, same event and same original calculations.

## Paired actual H06R4B independent witness

At each original every-71st scheduled event, time both the full original physical received-prefix scanner and WU18 bounded scanner. Alternating order reduces warm-cache bias. Compare byte-for-byte, then return ORIGINAL output to the live observer. No stateful callback executed twice, no state or decision replaced, no later quote read. Each witness compares all original 64×40 feature coordinates, 64 offsets and 64 group coordinates.

| Event frontier window | Pairs | Original logical rows | Bounded logical rows | Paired isolated speedup |
|---|---:|---:|---:|---:|
| 0 | 50 | 1,382,461 | 137,167 | 3.40x |
| 1 | 348 | 15,695,313 | 1,059,008 | 6.38x |
| 2 | 303 | 22,383,004 | 743,339 | 8.88x |
| 3 | 90 | 8,780,492 | 156,579 | 11.59x |

Actual scheduled witnesses: **791** / 2,126,208 identical original coordinates. Logical reconstructed rows **48,241,270 → 2,096,093**, 95.6550% avoided. Paired aggregate 0.870454s versus 0.111993s (7.77x isolated witness speedup), 789/791 faster. This measures logical reconstruction requests, not unique quote input, physical memory bytes, or whole-runtime speed. Actual mature result corroborates WU18 independent full-month-prefix fixture; it does not itself qualify a new build.

## Prefix parity and workload priorities

First 30k original WU19 control: all 27 settled trades before cutoff exactly match; 200 shared completed menu files and 4000 fields byte-identical. The last short-run partial menu file has a distinct terminal boundary and is excluded, not assumed equivalent. Immutable native prefill outputs and opportunity ordinals directly checked over the common prefix. Mutable terminal state is naturally different at the new horizon; no claim of an independent second full 105k run.

Window 2 measured H06R4D SurfaceEvent.observe 21,389 calls / 15.314 inclusive seconds; H06R4B probability/choices and base grid stack are nested and must not be added to this inclusive amount. Original 4D prediction 42,778 calls / 3.771 inclusive seconds; 4B prediction 42,778 calls / 2.548 inclusive seconds; H06R4B choices 21,389 calls / 2.318 inclusive seconds. Source identified exact event-local role/head math, not a reason to remove distinct roles or directions. Research capture 22.119 inclusive seconds, including 145,246 compression calls (3.936 self seconds), and receipt-map writes (7.612 inclusive seconds). Research delivery is report-only, not prediction work; prioritize independent investigation rather than conflating its cost with MT5 live inference.

The original 4B verify_natural helper contains a quadratic archive scan, but protected HoldPipeline.receipt does NOT call this helper. Do not optimize inactive diagnostic code as if it were an active runtime bottleneck.

## Reproduction / restore

Run `bash recovery/wu20_profile.sh --month 4 --engineering-prefix 105000 --out <fresh-dir>`; default `TL_MATURE_WINDOW=30000`. Existing WU16–19 source/tape pins and package environment required. `python recovery/wu20_finalize.py` generates the compact measured QC and first-prefix comparison against actual WU19 control. Diagnostic path is opt-in only, not used by approved runtime. Source is separately committed; recovery archive includes full native output NPZ, trades, receipt, chronological timing, profile data and manifest. No raw tape, large SQLite archive or menu files duplicated. Recreate these via the runner for full evidence comparison.

No model fitting, portfolio advice, live trading, or claim of profitability/survivability was made. The whole-month and live demo tests remain future work.


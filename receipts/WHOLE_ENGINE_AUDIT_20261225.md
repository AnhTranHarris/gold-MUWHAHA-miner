# Triple Ledger — protected 23,845-QPS whole-engine audit (2026-12-25)

## Scope and reference
- Protected commit 30b8354ee9a53bb385b023925f5d789052146e22; archive SHA256 a7efc15a1961f92dc34e2c00e43d7c17aa4921003471fc1085ab0afbb3615da8. All 1,095 manifest-pinned files checked. No production code, weights, policy, or accepted checkpoint modified.
- September Coinexx real bid/ask tape; offset 5,015,135, chunk 317, full-pretraining source plane, operational replay; no fitting or reference checks. Keep actual, Max Profit, Max Loss, independent directional/economic specialists, causal scheduling and 120,000 market-ms/1,200-quote ledger bounds. 550 is normal occupancy benchmark; 300,000 QPS is engineering goal, not a result.
- Fresh normal runs use operational witness disabled. Diagnostic allocation tracing isolated in copied runner and an interposed native malloc/calloc/realloc/new tracer, active only during native advance on the main replay thread. Counts exclude Python small-object allocator internals, other threads and custom pools. Trace times are not speed benchmarks. No changes promoted.

## Reference and current controls
| Run | Quotes | Wall seconds | End-to-end QPS |
|---|---:|---:|---:|
| Previously accepted receipt | 1,800,000 | 75.488946 | 23,844.55 |
| Current unchanged code normal | 1,800,000 | 139.489637 | 12,904.18 |
| Current unchanged code normal | 450,000 | 38.623427 | 11,650.96 |

Long run: advance 136.6342 s; 20,121 source offers, full scheduled/native match, 2,683 actual fills and settlements, 713 cents ending balance. Exact 57/57 operational checks versus previous current-environment control, despite witness setting difference; both 450k and 90k allocation traces also match independent normal runs 57/57. Historical 450k vs current witness 450k: all 23 specialist call counts unchanged, total measured upstream 11.8748 vs 23.3025 seconds; median individual timing ratio 1.8926. This is evidence of broad run/environment speed variation, not proof of its cause. Do not attribute the historical-record vs current speed gap to changed code, nor promote a slower candidate. Account depletes early in long normal tape, therefore sustained active-trade stress gate still required. No new walk-forward or MT5 qualification.

## Whole-engine execution timings
1.8M normal control; seconds of measured phases; not a claim all costs are unnecessary:
| Phase or specialist | Calls (where reported) | Seconds |
|---|---:|---:|
| Broad prediction | 171,848 decisions | 19.3579 |
| V16 | 1,800,000 | 11.6210 |
| Paired native execution | | 9.5407 |
| V20 | 1,800,000 | 8.9204 |
| V11 | 33,773 | 8.5514 |
| V18 | 291,973 | 5.4804 |
| V10 | 33,773 | 4.6078 |
| V6 | 33,773 | 4.5808 |
| V7 | 33,773 | 4.2740 |
| V21 | 1,800,000 | 4.2747 |
| V15 | 1,800,000 | 4.1073 |
| V19 | 1,800,000 | 3.9283 |

Total reported upstream timers 82.4613 s, whole-owner phases 30.3263 s. Arithmetic difference against 136.6342 s advance is 23.8466 s; timers are not asserted to be mutually exclusive and this difference is not all identified waste. Nine specialist stages V12–V17, V19–V21 each called on every quote (16.2M stage calls, 43.0768 summed timer seconds). Preserve necessary tick-sensitive checks; use event delivery only where dependency changes prove equivalence.

## Verified allocation turnover
| Instrumented quotes | Allocation requests | Cumulative requested bytes | Allocation requests/quote |
|---:|---:|---:|---:|
| 450,000 | 3,971,706 | 2,856,451,628 | 8.83 |
| 90,000 | 848,167 | 613,072,700 | 9.42 |

450k: 3,461,684 requests and 2,412,469,739 bytes via C++ operator new; 3,999,773 intercepted frees; 3,876 stack samples, none dropped. 90k: 883,795 frees, 837 sampled stacks, none dropped. Counts are turnover, NOT growing retained memory or a leak. Different tracer variants; not directly compare speed. 90k active segment exact callers:
- LightGBM: 45,001 prediction calls, four heap requests each (180,004 requests, 122,075,440 cumulative bytes); stack resolves to `BModel::operator()` -> `ProtectionBank::forecast` -> `SharedProtection::update` -> paired native step. `lineage/native_protection/protection.hpp` compact scalar heads already supported, leaf-index and multiclass transition families still require generic serving. Preserve output ordering, tree leaf IDs, class probabilities, missing-value behavior, joint economic heads. Resident upstream compact forest bank recorded 55,071 evaluations, zero fallbacks in this trace; do NOT conflate it with downstream protection.
- V15 observe: 8,364 allocations at 7,944 B, 66,443,616 B churn. V14 record map: 8,364 at 3,840 B, 32,117,760 B. Reuse generation-checked event slots rather than erase/reallocate; preserve all counterfactual and independent specialist fields.
- Source basis: probe observer 1,316 and decision 319 allocations each 49,912 B, combined 81,606,120 B. Source basis payload reported 49,896 B before allocation overhead. Share immutable source basis with bounded scratch/arena, expire by authorized ownership.
- Paired native `hg3::Framework::learn`: 8,952 at 4,200 B (37,598,400 B); review dependency equality before sharing common materialization, never merge independent policy states.
- R1/R2 rolling geometry `deque<Row>`: 22,500 allocations (9,360,000 B); separate one-hour market feature tape peak 26,144 rows, four-hour compact summaries not raw four-hour quote archive. Replace with source-owned bounded incremental geometry, preserving exact 228 coordinates/window boundaries. This is distinct from 1200-quote trade ledger.
- OrderReceiptOwner::row: 11,936 allocations of 408 B (4,869,888 B), despite witness disabled. Audit read dependencies, split execution-essential facts from report-only receipt materialization; external reporting consumes settlements; no removal without proof.
- R99: 620 of 696 source invocations fell back to Python (89.08%) through source packet callback. Complete native static calculation with exact reference tests; not a blanket waiver of specialized R99 behavior.

## Historical work and scheduling
- Six chronological agendas called ready() 1.8M times each = 10.8M polls. Total returned event IDs 961,348; at least 9,838,652 polls returned no IDs. Peak pending per agenda 16/5/15/5/15/4. Code in chronological_delivery/chronological_agenda.hpp schedules by erase and reinsert into independent ordered map/set nodes; due list sort/unique. Use one source-owned deadline/next/movement/gap dispatch with reusable typed slots, preserve every waking condition and same-timestamp ordering. Old-visits diagnostic counts hypothetical avoided visits, not actual scans.
- SOURCE_SEQUENCE_AGGREGATE: 489,168 queries, direct 158,375, **8,487,762 actual raw visits**, 44,754,192 legacy-equivalent visits, 218,031 block builds, 791,479 hits, five numeric fallbacks. Remainder still material; equivalent visits are not current actual scans.
- SOURCE_RANGE_OWNER: 215,825 requests, **6,519,664 actual raw visits** vs 23,597,184 equivalent, 107,520 blocks built and 1,067,345 reused. Combined actual visits 15,007,426 (counting repeated visits across counters, not unique quotes; not all unnecessary). Fuse common range/sequence primitives with exact numerical order; no silent simplification of features.
- SHARED_EVIDENCE: 218,017 path scans, 155,817 topology scans and 155,817 morphology scans (529,651 total scan calls); 719,703 path cache hits. Distinct outputs are legitimate; identify common primitive work, not assume all scans are redundant. V20 already shares common passage (2,360,957 visits; 4,837,505 independent visits avoided).
- ROLLING_BROAD_PATH: 171,848 decisions, 1,799,872 raw increments, 1,793,069 block builds, 7,784,093 cached deliveries; fixed 876,448 B. Audit block construction/demand and overlapping transformations; broad prediction is largest measured phase.
- SOURCE_RECORDS frame capacity 32,768 is an ordinal high-water mark in Sparse::resize (stores scalar capacity; std::map holds live records), NOT 32,768 resident frames. Peak live frames 39, live at end 0; peak probes 13, live 7; 20,121 issued frames/retired. Tree node allocation churn is real.
- Ledger peak **1,162**, end 508, cap 1,200, time-retired cumulative 1,799,492, count-retired 0, outside-window censored 27. Total retirements are lifetime throughput, not simultaneous retention. All quote identities observed sequentially, no trade-history accumulation inferred.
- External sample peak RSS 369.23 MiB. Four samples 30.2–36.2 s vs four samples 136.9–142.9 s: mean RSS +2.684 MiB, PSS +2.706 MiB, anonymous +1.309, file +1.397; excludes final teardown. Below 16 MiB gate on this run. Does not certify memory under all live/stress patterns.

## Ordered redesign and acceptance gates
1. Native allocation-free typed event arena + unified conditional chronological dispatch. Eliminate node churn, empty repeated polls, full basis duplication; reuse bounded scratch; all distinct authorities unchanged. Test reference schedules at gaps, tied timestamps, cap, all pending outcomes.
2. Protection native inference owner: exact leaf-index and multiclass tree compilation, fixed output workspace; shared model inputs and direct score delivery; validate every leaf/class, original protection decisions, costs and economics, not just scalar scores.
3. Shared source market/path/range/evidence owner: incremental common primitives, block demand, no independent historical fallback where equivalent causal state exists, exact numeric continuation and directional/economic outputs.
4. R99 native fallback completion and native dispatch coalescing V11, V12–V21; only event-driven stages proven safe; maintain per-tick trade monitoring and specialist maturity.
5. Paired execution state transition ownership and receipt demand: share identical inputs/transitions and allocations only, preserve actual/max-profit/max-loss authority and distinct state. Separate report-only telemetry from live loop while keeping essential settlement and training stream records causal and bounded.
6. Benchmark clean non-traced controls in the same environment; compare 90k active, 450k, 1.8M and high-balance stress (R03 multi-position remains an outstanding separate qualification). Require all 57 exact operational checks, complete relevant training/event stream and bounded witness match, hard 120,000 market-ms / 1200 quote cap, sustained memory plateau, no future data, unchanged specialist conceptual contracts, same-host and historical QPS improvement before promotion. No automatic promotion for an isolated diagnostic speedup. Goal 300k QPS = 3.33 microseconds total wall time per tick; verified earlier record remains 23,845 QPS, not current-host throughput. 

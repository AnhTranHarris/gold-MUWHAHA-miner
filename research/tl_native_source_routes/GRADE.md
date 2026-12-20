# Engineering QC — original R61/R99 source and adviser family

**Disposition: bounded engineering QC passed; not approved as a complete replacement or trading-performance promotion.** Earlier full quote population remains unchanged. No training or downstream tuning in this work.

- Across nine source bundles: 21,915 R61 real-fixture evaluations (2,435 rows each), 2,016 R99 real-fixture evaluations, 99 synthetic upper-mask domain tests. 64,512 original route policy decisions exact; maximum R61 error 3.040e-6, R99 3.576e-6. R99 basis/heads packet fixture timing 4.837 s → 0.233 s (~20.7x); this is packet-only, not quote throughput. 1,308 of 2,115 packet calls required exact original basis on a near-tree-threshold path; all retained full native original heads.
- Original R99/R61 adviser channels: 224 matched source rows under eight original fitted bundle contracts, 1,792 packet evaluations; 45 deliberately unavailable R61 stress cases per bundle, alternating independent loss eligibility. 447,008 valid fields and all validity masks identical; maximum absolute difference 3.755e-6. These stress tests are not live trade or training results.
- Exact same native received quotes, dynamically generated original source routes and actual native execution/ledger comparison:

| Cold start | Quotes | Original opportunities | Executed entries | Reference quote/s | Packet native quote/s |
|---|---:|---:|---:|---:|---:|
| Feb offset 3,000,000 | 12,000 | 99 | 89 | 343.27 | 352.85 |
| Sep offset 5,015,135 | 8,000 | 43 | 26 | 295.92 | 311.50 |

All 142 offer identities, timestamps, true masks, original parent sides, 4,544 policy decisions, pre-states, matured labels and seven native engine outputs exact; 115 executed-entry records identical. February test exercised native static/route packets before shared adviser handoff was added; September exercised the entire added handoff with 43 native adviser calls, independent Loss eligibility and 4,348 valid loss fields. September adviser values max abs 3.219e-6, all validity flags exact, and all trade/account outputs exact. September 42/43 calls needed exact nonlinear basis due tree boundaries. Actual tested raw masks reached bit 4; remaining bits exercised by domain stress, not claimed live coverage. Timing includes setup, no repeated-run statistical estimate. This is the original live-source regression configuration, not the most recent full high-volume native research lane or production full downstream backtest. Do not compare these qps directly with 80k+ directional research or 1,906 earlier differently scoped complete-performance samples.

Remaining bottleneck: quote-clock dependencies beyond the R61/R99 packet genuinely remain. This is not adequate to hit 2k full-system qps, let alone 30k. Priority remains actual original quote-clock and shared live source publication integration with previous broader opportunity generation; only promote with directional grade and full-system opportunity/trade preservation on the same population.

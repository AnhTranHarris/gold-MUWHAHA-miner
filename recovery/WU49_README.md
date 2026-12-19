# WU49: full source maturity deadline gate — rejected

The protected branch now carries the user-approved MQL5 development directive
and project instructions; the trading runtime remains WU44. This experimental
native overlay gates V12–V18 pending passes by chronological deadline crossings
and stops V19's monotonic maturity scan at the first not-yet-due row. No
frozen head math, BUY/SELL direction, authority, ledger window, or original
callback order was intentionally changed. The pure predicate matched 4,718,016
randomized deadline cases; full 45,000 April quotes executed, producing 1,059
offers, 122 entries and 121 settlements, identical trade CSV and all 17 native
output arrays. Persisted research receipts, H06 journals, all report SQL rows,
and observer/grid witnesses match. The final candidate receipt failed because
the stats reader got a path instead of a loaded library handle. Full approval
QC was therefore not completed. A delayed-fill counter wake edge also remains
unqualified; the code is explicitly research-only.

Warm throughput: protected 581.79 vs candidate 511.60 quotes/s. Full wall:
105.216 vs 117.971 seconds (candidate final receipt failed). Rejected, no
default promotion. No claim of speed gain.

Token/cost guard: recovery/qualify_triple_ledger_speed.py runs a single bounded
scope-matched qualification, reusing the existing 45k tape/control. It
stops a candidate that cannot beat the wall-time acceptance budget and runs
the original full QC only for a faster candidate. It never promotes code and
retains all produced checkpoint data. Verified compare-only on this rejected
candidate. The default 5% material gain threshold is engineering policy, not
the 2,000 QPS target. Requires the restored local model/tape/control assets,
not a fresh GitHub-only checkout.

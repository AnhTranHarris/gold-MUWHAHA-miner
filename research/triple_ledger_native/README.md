# Triple Ledger / Coinexx chronological execution
2026-12-17. Working source branch derived directly from the canonical
`carson/coinexx-r9-chronological-backtest-v1-20261112` commit
`de3e61702759af67f93eb12cff01084789357645`. The original Python R9 strategy,
tick contract, CLI, and MT5 report extractor remain intact. The additive
native-block transport dispatches the inherited C++ strategy at every original
received bid/ask row, preserving the raw order and same-millisecond ordinals.
The compiled strategy, not R9 v1.90, owns actual orders and exits.
No data, large trained weights, account reports or machine credentials are
committed. Source code is directly versioned rather than hidden in ZIPs.
This branch is public by owner's express instruction; no discovery promotion.

## Current run
XAUUSD; fixed 0.01 lot; at most one open position; 100,000 USD starting
simulated balance. Original native specialist mode 13, Maximum Profit influence
4.0, Maximum Loss entry authority zero. Native inherited exits, watchdog and
R03 risk rules; no imposed fixed 30-second hard close. The January cold-start
runs the original month-1 initialization. The protected month-2..9 runner
retains original Hold, early protection, trailing, corrective V5 observer,
survivability and E07 receiver; dynamic memory allocation is storage-only.
No synthetic offer schedule or future-side selection. No research grading
exports during the performance replay; active and received book mechanisms
remain bound. All 71,794,750 ticks are required for full-period claims.

## Data and dependencies (separate from Git)
See ARTIFACT_PINS.json and work/native_profit_baseline/nine_month_tapes.json.
In a restored workspace, the original approved runtime base and protected
archive already supply frozen models, model catalog data, native source
dependencies and binaries. The 20 pinned consolidated base parts plus
the original V5/R03 archive remain in Drive; restore with
`work/runtime/triple_ledger_cumulative/restore_approved_runtime.sh`.
Apply the already preserved cumulative overlays and build artifacts, not a
new approximation. The current delta's parent archive checksums are recorded
in ARTIFACT_PINS.json; keep those private in Drive, not in git.
Working directory expected: research/triple_ledger_native.
Use Linux x86-64 with Python 3.12, matching native runtime dependencies and
sufficient disk for the existing allocator. Optional TL_RAW_DIR points at
the existing pinned nine 16-byte bid/ask/time tapes. The source projection is
the existing full-order Coinexx B/A/time tape, not a resampled candle or a
new data copy; source-only extra columns are not native strategy inputs.

```bash
# Restore original model/config/native artifacts first; Git alone is NOT
# a self-contained model/weight/data distribution.
python work/lifecycle_population/prepare_workspace.py
python work/lifecycle_population/build.py
python work/lifecycle_population/build_protected.py
work/lifecycle_population/run_coinexx_january.sh /path/to/new-january-output
work/lifecycle_population/run_coinexx_protected_month.sh --month 2 --out /path/to/new-february-output --starting-balance-cents 10000000
```

Both runners default to complete month input and retain native/Python state
through every accepted computational block. An optional engineering-prefix
argument exists only for validating changes, never for monthly grading.

`run_original_fold_campaign.py --original-fold-baseline --out /path/to/new-campaign`
is available as an explicitly separate original monthly-fold benchmark: it
passes realized cash from one fully settled fold to the next, fails closed
at an unresolved position and does NOT preserve native adaptive memories
across month initialization. This is the original independent-fold design;
it cannot be presented as the requested uninterrupted cross-month learner.
A true cross-calendar-fold protected lifecycle handoff remains unfinished.
Do not silently use January's cold-start settings in later months.

The settlement CSV and atomic progress JSON are report checkpoints. They
do not contain a serialized C++/Python heap. Native replay must remain in one
long-lived process within each fold; if interrupted, exact restart means
replaying original quotes. Never advertise a chat background process as
persistent compute. Original WHATIF V5+R03 source is retained; a matched
current fixed-lot single-position causal report must still be executed or
located, not inferred from historical conditional opportunities.

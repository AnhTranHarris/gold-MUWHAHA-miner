# Triple Ledger — source-stage storage compaction (2026-12-17)

Parent: `51614347415394b227c63b1b1dd60981257f5757` (rolling 120-second operational book windows and matured causal learning).
This is an additive January engineering candidate, not a historical profitability redesign,
nor a live deployment. The inherited source formulas, BUY/SELL branches, model assets,
teacher maturation, opportunity scheduling, ledger cooperation, and lifecycle decisions
are not changed by this patch.

## Changes

- V12–V21 use a read-only view of the **received** chronological market tape. Every
  source clock rebinds at the current quote, preserves its original month-relative
  indexing, and exposes the new quote at precisely its original append point.
  This eliminates ten copies of the underlying quote transport without reducing
  source lookbacks (including genuine HTF market observations).
- The V12 peak label no longer copies the entire received tape; V13–V15 teacher
  peak slices also borrow the received range. No future quote can become visible.
- V20's three exact cumulative integer prefixes occupy 1025 slots each.
  The original longest difference uses 1024 events; decision-frontier and
  retained-index checks reject any unintended stale access.
- No raw tick data is included in this checkpoint. Existing source record archives
  and the probe-policy histories are preserved. Those may still grow; the three
  operational books are distinct and retain the existing 120-second contract.

## Reproduction

From the restored parent workspace, run:
```sh
python work/lifecycle_population/source_compact/build_candidate.py
D="$(realpath work/lifecycle_population/source_compact)"
TL_SOURCE_REFERENCE=1 TL_SOURCE_TRACE=1 "$D/launch.sh" january "$D/new_reference" --prefix 30000
TL_SOURCE_TRACE=1 "$D/launch.sh" january "$D/new_candidate" --prefix 30000
```

Use fresh absolute output paths because the inherited runner changes directory.
The reference and candidate both use the original chronological Coinexx tape,
upstream runtime, and fixed project baseline settings. No archived decisions
or future quote features are supplied. The instrumented run is an engineering
parity test, not an uncontaminated production-speed benchmark.
`qualification.json` and the paired receipts contain measured results; the
trace compares ordered input/output packet bytes and adaptive coefficient state.
The previous candidate remains available for rollback.

The next acceleration target is the repeated reconstruction of AOVL source
policy/probe matrices. It requires preserving original maturity and selection
semantics via incremental exact state rather than cutting the underlying
intelligence or simply shortening its lookback.

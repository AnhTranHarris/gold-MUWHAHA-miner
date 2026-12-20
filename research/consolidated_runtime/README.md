# Triple Ledger: consolidated causal runtime — first architectural migration

Protected reference: WU44 commit `402d1004eb91a9f5244419c2cfb388ec24cf9f27`. Restore its original Coinexx tape, compiled model assets, and source using `recovery/WU44_RESTORE_ORDER.json`. This candidate is not WU55, is not a specialist optimization, and does not replace the protected default.

**Mission:** full inherited Triple Ledger, faster genuine trading intelligence, additive cooperative adaptive intelligence, and date-independent walk-forward survivability. No new fitting, directional accuracy optimization, profit optimization, or live order deployment.

## Architecture

1. `runtime.cpp` is maintained C++ source, built once by `build.py`. `driver.py`, `execution.py`, `callback_bootstrap.py`, and `callback_bind.py` materialize the selected runner rather than rebuilding its chain of WU source patches at every launch. They retain inherited frozen source/model initialization and callback adapters.
2. The producer owns every chronological order decision, Actual/Maximum Profit/Maximum Loss native ledger, causal source clock, independent corrective mode, and the original authoritative HFT, PLERCI, watchdog, R03, hold, trailing, early/account decisions. No oracle, historical trade schedule, threshold, source math or lot/position rule is substituted.
3. The independent observer owns the *same* H06R4R–W, 4N, 4B/D/E/F and recipient/path verification calculations, BUY/SELL and three-book routing. A 15-int64 native execution-fact row supplies exactly the already received quote ordinal/clock, fill, settle, and open/request facts. Source rows are transferred only when published by the producer, with original identities. The worker advances its own original ledger/observer clock in order and expires its received source rows on the 120-second clock. Its output is evidence, not a trade command. One bounded block may be in flight; no raw dataset is duplicated to disk. Both lanes must finish before success.
4. Normal research reporting and the final advanced early-exit/account reports are retained. Every report is included in end-to-end wall time. `runtime_clock.py` measures phases without a Python call profiler.

The separation is a real executable architecture change, not a guarantee of reaching 2,000 qps. The legacy authoritative source graph (including V12–V21) is still inherited and still uses Python callback adapters; that graph is the next larger migration boundary. No claim that nine-month replay, recovery of both process owners after a host reset, January or new source-bundle transition, MT5 conversion, or walk-forward performance has been qualified. Benchmark-only, flat-account scenario; do not use as live software.

## Reproduction

From the restored workspace root:

```bash
python work/consolidated_runtime/build.py
TL_CONSOLIDATED_SPLIT=0 bash work/consolidated_runtime/run.sh --received-tape "$PWD/recovery/wu31_received_m4.bin" --engineering-prefix 45000 --out "$PWD/work/consolidated_runtime/control"
TL_CONSOLIDATED_SPLIT=1 bash work/consolidated_runtime/run.sh --received-tape "$PWD/recovery/wu31_received_m4.bin" --engineering-prefix 45000 --out "$PWD/work/consolidated_runtime/split"
python work/consolidated_runtime/check_quality.py recovery/wu54/control work/consolidated_runtime/split
```

Test against the same tape, same chronological account restriction (0.01 lot, one active position), and original entry/exit model. All 17 native arrays, trades, seven SQL tables, observer audit/grid files, H06 journals and prior receipts must match; the only excluded field is new execution-lane timing metadata. Existing proof receipts are retained. The current artifact has no raw quotes, archived trade data, or secrets.

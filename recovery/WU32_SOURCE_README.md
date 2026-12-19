# WU32 — prefix-independent native scanner owners
Parent: WU31 2fcd92142b7f9cc9bffbafe0f31ddbd95301c00b. Engineering only. No model refit, change of thresholds, gain/loss weights, BUY/SELL logic or order authority.

## Changes
- R61/4T: original update, reason and emission formulas are extracted verbatim. A bounded absolute-index quote deque preserves all four rolling time windows, sixteen directional-change states and exponential accumulators. Fixed 128-change features require 129 quotes even when sparse quotes exceed 120 seconds; these are raw feature inputs, not operational ledger records. Expire other quotes immediately after updating the original shortest required index.
- H06R4B observed grid: replace construction of four entire-tape bar indexes with a causal, incremental, close-only bar owner. Retain 30-second quote context and the completed bars required for all original eight-bar metrics, including their preceding close. Original BUY/SELL path scan, 64-row event schedule and 40-column math remain unchanged. No label calculation or future quote is passed into the scanner. Existing physically truncated diagnostic witness is preserved.
- Both C++ owners provide explicit state codecs, structural validation, suffix-only entrypoints and handle replacement at the same WU31 actual/corrective downstream boundaries. Source pins, SHA256 and canonical re-export are recorded. Imported grid state can attach to an existing live tape for integration; the independent test uses only the suffix instead. Neither owner serializes a pointer, frozen weight file or full tick tape.
- WU31 original quote/observer schedule and all actual/corrective lifecycle callbacks are kept. Parent replay checkpoints can be skipped only for requalification, not the trading path.
- This is component-level independent process continuation. The full runtime still needs fresh construction/reattachment of other owners and existing Python report observers still access past quotes. No claim of end-to-end broker recovery or profitable live trading.

## Build and qualify
From WU31 restored source and dependencies:
```sh
python work/lifecycle_population/warm_lifecycle/build_scanner_state.py
python work/lifecycle_population/warm_lifecycle/build_grid_state.py
python recovery/wu32_scanner_qc.py /path/to/april45k.bin /path/to/WU31/April
python recovery/wu32_scanner_edge_qc.py
TL_COMPONENT_AT=41725 TL_LIFECYCLE_AT=41725 TL_DOWNSTREAM_AT=41725,41765 TL_WU31_RETEST_PARENT=0 bash recovery/run_wu32_scanner_candidate.sh --received-tape /path/to/april45k.bin --engineering-prefix 45000 --out /path/to/WU32/April
python recovery/wu32_scanner_qc.py /path/to/april45k.bin /path/to/WU31/April /path/to/WU32/April/wu32_r61_41725.bin /path/to/WU32/April/wu32_grid_41725.bin
```
The independent tests supply a freshly started interpreter only the native snapshot, subsequent quote suffix and original expected output bytes; no earlier tape prefix is provided. The inherited scanner is used only in the reference process. The engineered tests are not a population performance report. The received tape is not duplicated in the delta.

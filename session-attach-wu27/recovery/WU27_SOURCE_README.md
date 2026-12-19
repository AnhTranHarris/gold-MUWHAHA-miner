# WU27 — portable bounded cooperative component state

Additive received-stream engineering candidate on WU26
(22c69d4cce3f2b25b762dd09bc678a83d075e466).
No historical trade records drive direction selection. No change to the
approved WU16 default or the WU26 causal comparator's execution settings.

## Scope
- Canonical little-endian field serialization of Actual/Maximum Profit/Maximum
  Loss ledger payloads, ordinal indexes rebuilt from resident rows, pending
  virtual outcomes and independent BUY/SELL persistence/executable contracts.
- Four specialist timed-context stores; reciprocal teacher/recipient moments,
  calibration, context publications, and bounded AOVL records/pending state.
- Native account state and complete current Position/Track/Order fields.
- No raw process address, function pointer, C++ object-padding copy, entire
  historical by-id vector or report trace in the checkpoint.
- Atomic disk payload, SHA-256 and pinned source/model scope; native canonical
  validation, rejection of truncated input, fresh object rehydration only at a
  matching committed native frontier. All restore checks precede replacement.

## Engineering verification
Build the new candidate:
```bash
python work/lifecycle_population/warm_lifecycle/build_component_state.py
```
Run with a natural committed frontier of an independently received tape
containing an open position (fixture: May 10,000 quotes, frontier 5075):
```bash
TL_COMPONENT_AT=5075 bash recovery/run_wu27_component_candidate.sh \
  --received-tape /path/to/received.bin --engineering-prefix 10000 --out /path/to/run
```

The isolated QC process decodes the portable bytes without creating a native
trading engine. It then continues the three ledger stores using only newly
received suffix quotes and contemporaneous simulated Actual execution
acknowledgements. The terminal witness is decoded only after suffix processing.
This is a ledger-bookkeeping test, NOT a standalone trading bot or historical
direction matching. No quote prefix is replayed.

## Promotion blockers
WU27 is not portable restoration of the complete runtime. Source AOVL
matrices/cursors/frames, advanced hold and trailing learners, remaining native
shadow/order relationships, report-journal continuity, and Python callback
specialists require recovery contracts and runtime tests. Two of the four
specialist context stores were empty in the retained WU26 end-to-end
configuration; populated-state integration of those paths is not demonstrated
by the May fixture. No specialist or ledger is disabled by WU27. Actual
authenticated MT5 account reconciliation and genuine post-September walk-forward
qualification remain required.

Fresh-process QC (run after the candidate completes; source shared libraries
must be available through the restored runtime library path):
```bash
LD_LIBRARY_PATH="$PWD/work/runtime/triple_ledger_cumulative:${LD_LIBRARY_PATH:-}" \
PYTHONPATH="$PWD/work/lifecycle_population" python recovery/wu27_qc.py \
 --run /path/to/run --control /path/to/wu26_control \
 --binary work/lifecycle_population/warm_lifecycle/engine_component_state.so \
 --tape /path/to/received.bin
```

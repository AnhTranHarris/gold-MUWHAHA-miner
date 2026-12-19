# WU31 — paired downstream and pending-exit recovery
Parent: WU30 bd440807d4c78dfa0f23139410ac4c64ba28ea47. Engineering-only, no model refit, threshold adjustment, new order authority, or raw dataset duplication.

- Restore native Actual and corrective account positions, active downstream lifecycle records and side-specific Hold/trailing/protection state at matching received frontiers. Existing WU27–30 ABIs are reused, not replaced.
- Independently decode fourteen downstream Python owner groups (HFT07/HFT09, PLERCI, menu identity, advanced Hold observation/contract/memory and bounded reporting cursors). Restore shared HFT packets and prefix views, distinct corrective and Actual callbacks, explicit release counters, and observed memory streams. Native pointer-backed arrays retain stable addresses while their contents are restored. Frozen models, callback bindings, unexported opaque scanners, and remaining archive-backed report stores continue to be attached.
- SQLite backup and reconstruction of the actual 4R/4S observed-event journal; canonical digest and row counts must match before continuing. No tape, pointer, executable code or fitted model in the owner wire.
- Targeted recovery around observed April guard request 41764, next received settlement 41765. The first test recovered both accounts' real phase-3 pending exit and reproduced 17 native arrays and the settled journal exactly. The later engineering split preserves original observer window boundaries instead of shifting them. See QC receipt for results of the schedule retest.
- Read-only pending-exit reconciliation contract refuses missing, duplicated, partial, stale or conflicting broker evidence. Simulated acknowledgements exercise the contract only; authentic MT5 broker reconciliation and full independent process restart remain unqualified.

Run from the verified WU30 attachment. Use original received fixtures (reconstruct locally from the pinned Coinexx data; do not copy the dataset):
```sh
TL_COMPONENT_AT=5075 TL_LIFECYCLE_AT=5075 TL_DOWNSTREAM_AT=5075,7874 bash recovery/run_wu31_downstream_candidate.sh --received-tape /path/to/may10k.bin --engineering-prefix 10000 --out /path/to/may_run
TL_COMPONENT_AT=41725 TL_LIFECYCLE_AT=41725 TL_DOWNSTREAM_AT=41725,41765 bash recovery/run_wu31_downstream_candidate.sh --received-tape /path/to/april45k.bin --engineering-prefix 45000 --out /path/to/april_run
```
Use TL_WU31_RETEST_PARENT=0 solely to skip repeated parent **checkpoint testing** during schedule retesting; this does not change any trading model, callback, ledger, or runtime authority. It is explicitly recorded in restart scope.
April month04.bin: original first 45,000 packed 16-byte quotes, SHA256 bc868e6b8bd4c85584dce70196ee9cbd52826d71134c5eb01955a33c2b2d79fb.
May month05.bin: ordinal 4440198 through 4450197, SHA256 e3f92dcdcf6c46938cb17076e6e67c9194ca7eeea864e2608690e8ebbd29cad0.

# WU33 — causal shared observer transport and deferred grid witness
Parent: WU32 96b19fee36a819f9b824bd5b4e9dfb6cbcdd7d86. Engineering-only candidate. No change to frozen heads, weights, independent BUY/SELL scoring, trading authority, ledger memory, or model fit.

- Share an actual received-quote context between R61 fill notification, H06R4B hazard cash/settlement, H06R4N directional-hypothesis feature and H06R4E atlas observers. Advance only to the observed quote ordinal; the input source is consumed via bounded 4096-row suffix slices. Retain raw quote context for the exact inherited time windows, plus the predecessor's 30-second prefill context for a genuine active fill. A sparse/session-gap predecessor can be older in time; it is feature input, not historical ledger state. Active path capture expires after 32 seconds.
- 4N uses the original native scanner and separate BUY/SELL features on the minimally rebased quote window. Original 32-column features, relative offsets, absolute fill ordinals, masks, teacher/model forecasts and policy calculations remain unchanged.
- 4E uses the original independent scalar geometry on the local fill-to-event window; it builds the whole-tape gap vector only during final forensic verification. 4D's extracted event-local policy has no quote or fill loads (bytecode assertion). Remove the unused full-prefix argument, not any prediction or role.
- Every previously scheduled 4B packet witness is still qualified. Record its exact packet digest on disk and compare to the unchanged original grid with one reference index and causal frontier queries outside the callback. In addition, physically truncate the original scanner for the first and last witness. This changes the verification schedule for an offline engineering checker, not the trading policy; fewer repeat full-index builds. The WU32 native causal grid remains active.
- Explicit canonical checkpoint includes bounded raw quote context and active fill coordinates, not pointers, earlier tape, or model assets. Native position, lifecycle and scanner recovery from WU31–32 remain in use.
- In fresh-process qualification the child receives only the state, subsequent received suffix and operation identities/expected digests. Each actual operation is also checked independently against the unchanged original full-prefix formulas in the reference process.
- This is component recovery plus integrated parity, not complete process/broker recovery. Existing native runtime constructor and several other report owners still need reattachment; full historical forensic verification still has its own tape access. The per-operation audit file is for engineering qualification; live mode is not yet provisioned. No speed or profitability promotion from these limited engineering test windows.

## Reproduce
Use WU32 verified source/assets and received tape fixtures:
```sh
TL_COMPONENT_AT=5075 TL_LIFECYCLE_AT=5075 TL_DOWNSTREAM_AT=5075,7874 TL_WU31_RETEST_PARENT=0 bash recovery/run_wu33_observer_candidate.sh --received-tape /path/to/may10k.bin --engineering-prefix 10000 --out /path/to/WU33/May
TL_COMPONENT_AT=41725 TL_LIFECYCLE_AT=41725 TL_DOWNSTREAM_AT=41725,41765 TL_WU31_RETEST_PARENT=0 bash recovery/run_wu33_observer_candidate.sh --received-tape /path/to/april45k.bin --engineering-prefix 45000 --out /path/to/WU33/April
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python recovery/wu33_observer_qc.py /path/to/april45k.bin /path/to/WU33/April
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python recovery/wu33_observer_edge_qc.py
```
WU31 parent checkpoint retests are deliberately skipped, not the trading path. Previous raw tapes and WU31–32 artifacts are referenced and not duplicated.

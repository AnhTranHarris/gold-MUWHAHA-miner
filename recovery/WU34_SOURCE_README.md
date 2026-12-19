# WU34 — native Hold clock and event-owner reconstruction

Parent WU33: a67e81a5a4d6286f88da5480cda0584e935571c9. This is a non-trading engineering candidate. No model or weight change, no removal of independent BUY/SELL mechanisms, no new trading authority, and no historical report optimization.

- Native dispatch now executes the same inherited H06 body in a separately callable method; the ordinary simulator invokes it at the same point in the quote lifecycle. No policy is replaced. Trace recording is opt-in at selected engineering boundaries, not mandatory per-quote transport.
- Canonical binary owner codec covers H06R4R, 4N, 4B, 4U active clocks, 4B nested action/branch/surface/atlas/sequence contracts, 4D/4E/4F journal rows and 4F paths, 4W maturity queue, request ordinals and delivery counts. The existing WU27 dual/loss and actual pending execution codec remains in use.
- WU34 checkpoints reject truncated state and restore without advancing a quote or changing the existing engine boundary. The native independent continuation API builds a separate ReplayState using the original constructor, then binds fresh process-local typed callbacks and restores explicit owners (no saved callback addresses).
- A fixture worker sees only the starting state, bounded pre-frontier quote context, received suffix and recorded execution facts/callback replies. The parent feeds actual acknowledged fills and settlements and previously recorded 4U callback responses; the independent native event dispatch regenerates its other callback arguments, clock transitions, and terminal native owner/ledger state. These callbacks acknowledge events rather than perform fresh downstream inference. Expected terminal checkpoints are used only for comparison. Old full-prefix pages are inaccessible and absent; the prefix portion of the last unaligned memory page is zero, not prior quotes.
- Fact/callback streams are offline diagnostics, not production input or a trading authority. The fresh process does not generate entry decisions, hold/exit decisions, or account execution; whole-runtime reconstruction and authenticated MT5 broker reconciliation remain unqualified. Other inherited components have prior independent codec evidence but are not yet reattached in this same reconstruction. The codec still carries the inherited report journal vectors; moving sealed records to disk with stable active references is a separate step before full-population use. Checkpoint sizes may grow with report history; no throughput promotion is claimed.

## Reproduce

Use the verified WU33 parent assets and fixtures. Build then run:
```sh
python work/lifecycle_population/warm_lifecycle/build_native_reconstruct.py
TL_COMPONENT_AT=5075 TL_LIFECYCLE_AT=5075 TL_DOWNSTREAM_AT=5075,7874 TL_WU31_RETEST_PARENT=0 bash recovery/run_wu34_native_candidate.sh --received-tape /path/to/may10k.bin --engineering-prefix 10000 --out /path/to/WU34/May
TL_COMPONENT_AT=41725 TL_LIFECYCLE_AT=41725 TL_DOWNSTREAM_AT=41725,41765 TL_WU31_RETEST_PARENT=0 bash recovery/run_wu34_native_candidate.sh --received-tape /path/to/april45k.bin --engineering-prefix 45000 --out /path/to/WU34/April
python recovery/wu34_native_qc.py /path/to/WU34/May /path/to/may10k.bin
python recovery/wu34_native_qc.py /path/to/WU34/April /path/to/april45k.bin
```
Primary system parity uses WU31 qualified reference native arrays, trade rows, downstream receipts, and real guard event fixture. No fresh parameter fitting. No duplicated quote tapes.

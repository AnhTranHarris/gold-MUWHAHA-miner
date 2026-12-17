# Speed8 — native transport compaction and resident execution

Preserve the full inherited Triple Ledger and all original intelligence. Speed8 is explicit opt-in on top of Speed7, never an invisible behavior change. It addresses redundant data transfers and deterministic static cache growth, and makes progress on true recovery without falsely claiming that the original native heap has been serialized.

## Compact exact local authority
The inherited local callback concatenated every prior 30-column raw and 210-column sequence row on each new opportunity, and Speed3's prefix carried redundant 129-field static packets in a growing historical dictionary/list. Speed8 reads the native synchronous prior arrays in place and keeps their full exact immutable prefix witness, original groups and four predictions, actual mutable outcomes, and original Speed7 online learner. Native C++ range detection (Speed7's checked byte comparator) re-evaluates only changed/new frozen-inference rows. Rolled-back immutable suffix projections stay available only as verified deterministic cache; speculative data and maturity updates are never committed. The 16-entry recent cache contains only reproducible static row results, not adaptive evidence or a truncated lookback. No feature, source specialist, BUY/SELL separation, label/release rule, downstream path, or learned parameter was removed.

- `transport_qc.json`: actual prior concatenation plus exact prefix comparison vs direct native range comparison, generated arrays, 100k prior rows — **3.39x isolated transport acceleration**, 194,400,000 bytes of redundant historical concatenation avoided per call (5.832 GB per 30 calls). This is not a whole-engine speedup.
- `local_qc.json`: real original frozen V5 local models; 318 generated chronological callbacks including historical revision, speculative changes, rollback. All 41,022 output values matched both original full local authority and the actual Speed3/7 local transport oracle. Reference unjitted steps used because full runtime dependencies were unavailable. Measured small-case Speed7 0.365s vs Speed8 0.336s; do not extrapolate to full population. Static cache 345 vs 16 entries; the complete original raw/sequence prefix and consumed learning evidence remain present.

## Durable same-process execution
`resident.py` is a detached supervisor for the existing pinned historical simulation on a **durable Linux/WSL host**. It uses boot ID + PID/start tick checks, exclusive output ownership, durable log and atomic state receipts, and cooperative original RunControl PAUSE/STOP. Closing the launching terminal does not deliberately kill the process; this cannot guarantee survival of OS shutdown, host eviction, or a platform killing the process group. No automated restart with a stale native heap. The actual native state is retained while the original worker remains live.

- `resident_qc.json`: detached synthetic stateful worker with original RunControl, independent launcher exited, same worker PID across pause/resume, exact cumulative checksum, duplicate launch and stale-boot resume refused. Not an actual full Triple Ledger runtime test.

## Real subsystem state serialization
`capsule.py` atomically serializes global/local accelerated V5 learner state, committed query/maturity pointers, SHA-256 witnesses of native immutable and consumed prefixes, and compact local projections. Scope + native frontier + numerical payload integrity are checked; no pickle, duplicate historical tick tape or unverified continuation. The snapshot is overwritten locally rather than continually archived. On pause/stop or each 1 million received quotes (configurable), capture the latest available component state; optional capsule write failure is logged and the ordinary original checkpoint continues. Available capsule is **NOT** the native entry/lifecycle engine heap; cold full-engine restore is deliberately not connected. Only an independently proven native continuation can hydrate these components; original chronology replay is still required after a real host reset until all native state has an equivalent durable representation.

- `capsule_qc.json`: actual V5 source and frozen local banks, generated causal sequence; snapshot at 170 opportunities then 110 exact continuation queries, 14,300 matched output values, five scope/frontier/prefix mismatches rejected. 16,435-byte test capsule; size grows with compact projections, not raw quotes or sequences.

## Reproduction and qualified parent
Run from `research/triple_ledger_native`, with the original pinned artifact tree and native build prerequisites installed:
```sh
bash work/lifecycle_population/speed7/build.sh
OPENBLAS_NUM_THREADS=1 python work/lifecycle_population/speed8/test_local.py work/runtime/triple_ledger_cumulative
OPENBLAS_NUM_THREADS=1 python work/lifecycle_population/speed8/benchmark_transport.py
OPENBLAS_NUM_THREADS=1 python work/lifecycle_population/speed8/test_capsule.py work/runtime/triple_ledger_cumulative
python work/lifecycle_population/speed8/test_resident.py
# Engineering qualification only; independent native settlement parity is still required.
TL_SPEED8_PARITY=1 TL_SPEED7_PARITY=1 TL_SPEED6_PARITY=1 bash work/lifecycle_population/speed8/launch.sh january /new/engineering --prefix 12000
# Durable-host run, once paired complete native-engine qualification succeeds.
python work/lifecycle_population/speed8/resident.py start /new/run january
python work/lifecycle_population/speed8/resident.py status /new/run
python work/lifecycle_population/speed8/resident.py pause /new/run
python work/lifecycle_population/speed8/resident.py resume /new/run
```
Original baseline, Speed6 and Speed7 launchers remain intact. Pinned parent launchers and both callback/checkpoint hooks compiled. Full original native engine, live MT5, cross-month native handoff, and Jan–Sep trade report are not qualified by these component tests. Do not multiply isolated speedups into a claimed whole-system throughput.

# Warm lifecycle WU04 — exact cooperative recipient transport and event kernels

Parent checkpoint: WU03 commit `7a8b36b978d665a3b14f31cef41212360a94738f`. WU02 faster control remains recoverable. Original full inherited protected entry, independent BUY/SELL intelligence, all downstream specialists, and chronological tape remain intact. No model fitting, rounding, weights, authority, risk rules or target changes.

## Focused profiling

The full protected 30,000-quote August control produced 4,552 H06R4D events; Python called the source event-policy function 100,144 times (10.31 seconds cumulative in the instrumented run). H06R4B's 4,552 policy choices consumed 3.21 s; rolling recipient capture 7.05 s. Python JIT compilation was 20.64 s in the instrumented run; not recurring per quote. Remaining V17 original structural-state calculations include 82,740 calls to statefeat; further exact reuse is a separate hotspot, not changed here. See `wu04_profile_summary.json` and the raw cProfile witness. Profile time is not a benchmark.

## Implemented candidate

- Reuse prerelease native H06R4D seven-horizon, two-latency, five-role original event kernel (previous source in speed4) and H06R4B independent mode/role/adaptive-memory kernel (previous source in speed5). The source predictors and original frozen banks are unchanged. All original and shadow thresholds, role guards, maturity semantics, and native memory inputs are retained. Unsupported ABI/domain conditions use the original implementation. Both kernels have separate opt-in exhaustive source comparison flags. No future outcomes or retrospective quotes provided to any policy.
- C++ adds a metadata-only switch in the original recipient reader and explicit recipient identity API. The original full-history ABI retains all 300 history, 24 path and 134 R1 coordinates. Only seven recipient functions that return metadata plus their own journal/menu packet use metadata-only mode. No historical source record, model input or full read is removed.
- Batch verifier still calls every original native recipient at the current frontier and at its exact strict maturity boundary; compares original metadata, recipient identity and double payload for every independent row. Synchronous borrowed pointers are to immutable NumPy arrays; no pointer retained. All existing Python identity, dedup, source, disk-commit and lane checks are kept. 57,870 receipts, 115,740 original native checks, 3,016 calls into batch verifier: 112,724 Python-to-C++ calls avoided relative to two separate recipient calls per row.
- WU03 bounded native menu residency, exact original geometry reuse, report-key cache and durable archive retained. Peak 1,126 rows, 5,672 retired, 798 resident: same qualified bounded memory behavior.
- Both kernel boundary tests: 2,400 independent events each, 144,000 fields each exact. Full inline parity replay: 4,552 H06R4D and 4,552 H06R4B event packets, 546,240 actual decision fields byte-identical to original. 267 opportunities, 41 identical settled trades; exact 17 native arrays, 1,660 menu array fields, 85 Early Exit shard fields, 87,015 logical research records, 870 shared packets, 225 frontiers and 3,685 derived account evidence records. All original lifecycle and HFT canonical receipts exact. The report-only database integrity checks pass.

## Reproduction

Restore pinned WU03 and its parents from Drive, including original Coinexx tape and original frozen model assets. Compile isolated candidate:
```bash
python work/lifecycle_population/warm_lifecycle/build_recipient_batch.py
g++ -O3 -std=c++17 -fno-fast-math -ffp-contract=off -shared -fPIC work/lifecycle_population/warm_lifecycle/surface_coop.cpp -o work/lifecycle_population/warm_lifecycle/_surface_coop.so
g++ -O3 -std=c++17 -fno-fast-math -ffp-contract=off -shared -fPIC work/lifecycle_population/warm_lifecycle/hazard_coop.cpp -o work/lifecycle_population/warm_lifecycle/_hazard_coop.so
```
Control flags unchanged:
```bash
TL_WARM_STAGE=rolling_delivery TL_HFT_CANONICAL_MENU=1 TL_HFT_SHARE_LIVE=1 TL_RESEARCH_SPOOL=1 TL_BOUNDED_FINAL=1 \
bash work/lifecycle_population/warm_lifecycle/launch.sh --month 8 --engineering-prefix 30000 --out "$PWD/wu04_control"
```
Candidate uses identical flags plus `TL_MENU_EFFICIENT=1 TL_MENU_BOUNDED=1 TL_MENU_REPORT_CACHE=1 TL_RECIPIENT_BATCH=1 TL_SURFACE_COOP=1 TL_HAZARD_COOP=1`. Add `TL_SURFACE_VERIFY=1 TL_HAZARD_COOP_VERIFY=1` for full inline original-versus-native QC (not speed measurement). A fresh output directory is mandatory. Use `compare_menu_efficiency.py CONTROL CANDIDATE` to compare exact files and logical DB records. Use `TL_FULL_PROFILE=1 TL_PROFILE_OUT=PATH` only for independent profiling, not throughput. Boundary fixtures are `test_surface_coop.py`, `test_hazard_coop.py`.
 
## Limitations

Protected 30,000 chronological August quotes, original full lifecycle, $100,000 initial capital, 0.01 lot, one actual position, existing Max Loss entry authority configuration. This is engineering parity/throughput, not profitability training or live walk-forward validation. The full nine-month population and longer-duration memory bounds are not qualified yet. Source remains explicitly opt-in. No claim of 30,000 quotes/s. No raw quotes duplicated into recovery.

## Measured protected serial A/B/A replay

| Run | Processing seconds | Quotes/s |
|---|---:|---:|
| Retained control A | 79.921 | 375.37 |
| WU04 candidate B | 75.269 | 398.57 |
| Retained control A repeat | 97.460 | 307.82 |

Inline instrumented verification: 354.31 quotes/s (not throughput comparison). Candidate improved 6.18% versus the faster control and 29.48% versus repeated control. Host timing varied; conservative gain is the first comparison. Exact parity passed against both controls. Qualified as the opt-in engineering candidate, with the previous control retained; not a live or full-population release. See QC JSON for receipts and fingerprints.

# WU19 — native V19/V20/V21 dependency delivery

Protected parent WU16. WU17 and WU18 research options remain disabled. **Approved complete-engine runtime: WU16 unchanged.** No change to original directional, ledger, lifecycle, account, or adaptive owner rules. No predictive cache shared across specialists or across events. No change to rolling 120-second market lookback, entry/hold/exit decision ordering, thresholds, frozen model weights, source features or training.

## Transport architecture

The existing grouped receiver already prepares the shared market geometry natively. WU19 removes repeated ctypes row decoding by using a synchronous C++ CPython/NumPy ABI adapter, with read-only borrowed input views and three writable receiver-owned output views. The original independent stage owners run once per row in the original order. No callback or view is kept across the native receiver boundary. The existing qualified direct V19/V20 kernels are limited to active grouped destinations; V21 uses independent immutable renewal tables, original per-origin adaptive state, and native output destinations. Original allocated paths retained for disabled mode.

| Stage | Packets | Ordered specialist rows | Direct destination arrays | Logical output copy bytes avoided |
|---|---:|---:|---:|---:|
| V19 | 8,566 | 9,727 | 29,181 | 70,190,032 |
| V20 | 8,566 | 9,727 | 29,181 | 57,272,576 |
| V21 | 3,762 | 3,811 | 11,433 | 19,237,928 |

Real protected April diagnostic: 146,700,536 logical output-copy bytes removed, not peak RSS or GPU memory. 77,417 original input views / 4,198,156 original coordinates compared exactly. Direct owner kernel deliveries V19 9,727, V20 9,727; 3,811 independent V21 stage reference checks, 3,811 renewal comparisons, 6,486 mixture comparisons, 518,880 immutable centroid norm rows reused.

All nine fold fixture: 648 specialist rows, 527,796 output coordinates exactly equal; causal per-origin state and owner order checked. Median isolated fixture speedup 1.447x over alternating matched pairs. Fixture is not the whole runtime.

## Protected throughput and output gate

30,000 chronological real April quotes, full connected engine, initial simulated capital $100,000, fixed 0.01 lot and one open position. Identical control native output archive and trades CSV to restored WU18 control. Fresh separate full comparators include 17 native arrays, exact settled trades, menu evidence, bounded export, research and account paths, lifecycle receipts and canonical HFT receipts. No training or real-money performance claims.

| Run | Whole quotes/sec | Warm tail quotes/sec | Exact |
|---|---:|---:|---|
| wu19_control | 435.74 | 632.51 | True |
| wu19_verify | 438.05 | 614.87 | True |
| wu19_candidate | 388.22 | 536.63 | True |
| wu19_control_repeat | 417.49 | 590.07 | True |
| wu19_candidate_repeat | 428.88 | 607.98 | True |
| wu19_transport_only | 422.27 | 609.83 | True |
| wu19_transport_only_repeat | 421.38 | 590.33 | True |

Strict gate: combined False; transport-only False. Two timed candidates must both outperform every matched control on both whole and warm-tail measures, in addition to complete output parity. Instrumented diagnostic excluded. Unqualified candidate is kept opt-in, never silently enabled. This engineering prefix does not establish full population runtime, profitability, or walk-forward survivability.

## Restoration and test commands

- Build: `g++ -O3 -std=c++17 -fno-fast-math -ffp-contract=off -shared -fPIC -I"$(python -c 'import sysconfig;print(sysconfig.get_paths()["include"])')" -I"$(python -c 'import numpy;print(numpy.get_include())')" work/lifecycle_population/warm_lifecycle/dependency_packet.cpp -o work/lifecycle_population/warm_lifecycle/_dependency_packet.so`.
- Fixture: `python work/lifecycle_population/warm_lifecycle/test_dependency_packet.py`.
- Optional candidate: `bash recovery/run_candidate_wu19.sh --month 4 --engineering-prefix 30000 --out <new-dir>`. Set TL_DEP_V21_RENEWAL=0 to isolate transport; TL_DEP_PACKET_VERIFY=1 for original-view/reference checks. For protected rollback, clear WU19 flags and use original WU16 launcher.
- Overlay WU19 over verified WU16, WU17, and WU18 archives, in that order. No source tick tape duplication. Reconstruct identical native NPZ aliases using the WU19 restore script. Full research SQLite files are not duplicated; original benchmark artifacts and comparator receipts retained.


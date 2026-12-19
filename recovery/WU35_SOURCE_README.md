# WU35 — immutable H06 research journals and fresh base-contract inference

Parent: WU34 32694f882fcf68ca1c2504e538cb3d9116b03de3. No model fit, trading thresholds, decision authority, ledger windows, or inherited BUY/SELL computations changed. This is a protected engineering candidate, not an MT5 deployment.

- Replace precisely four append-only or eventually immutable native research journals (4D surface, 4E atlas, 4F sequence and 4F path) with stable absolute ordinals, a mutable suffix and append-only disk blocks of 256 records. D/E completed rows are immediately eligible; 4F seals only below every active pending-row/path reference. No closed row is accessed by trading computations. Partial final blocks and active records remain in the canonical checkpoint. Every row remains available in original order to legacy report APIs, with a bounded block-range API for future streaming reporters.
- Each sealed disk block extends a SHA-256 chain; no rescanning of the prefix during normal quote processing. Synchronize disk at explicit checkpoint boundaries. The ordinary handle creates exclusive named report files in the run folder; independent continuation needs only the prefix count and chain, never historical report bytes. It starts a new temporary file for newly sealed rows. Earlier report bytes remain separately preserved in the original journal files. Full report reattachment to a fresh runtime is still a separate integration.
- WU34 full-native owner codec is retained only as an explicit regression comparator. At six protected frontiers, build the legacy wire once for comparison, not as the regular recovery payload. The engineering wrapper does this deliberately; normal candidate dispatch does not. The prior C++ quote/ledger math and order of callback dispatch stay unchanged. The existing final Python research report still uses its legacy array-oriented interfaces; the new bounded report ABI is available but not yet used by all final consumers.
- WU35 continuation rebinds the original base H06R4U ContractEventConsumer.observe and resolve in fresh process-local callbacks, using only the bounded quote context plus received suffix and immutable model assets. Fixed/adaptive forecasts, independent sides, choices, bar outputs and request resolution are regenerated. No recorded 4U response is supplied; actual expected callback and forecast evidence is compared after execution. Previously observed unresolved coordinates are restored only as needed by the original resolve method. The qualification refuses any attached native 4U bank absent an independent binding. Other 4R/N/B/E/W callbacks are still acknowledged in the isolated test and actual fills/settlements are supplied as acknowledged facts. The ordinary integrated run retains the full original 4U/V/W handlers, native books and all other inherited specialists; the test is not full autonomous runtime restoration.
- The C++ synthetic spool fixture exercises 200,000 rows, 40-row mutable references, every report byte, metadata-only continuation and failed unsafe operations. The real-tick fixtures compare the entire native owner and all 17 arrays, trades and downstream receipts, preserving HFT08 pending execution. Independent disk checker streams the actual files and verifies the digest at each checkpoint.
- Linux prototype uses POSIX positional I/O, fdatasync and OpenSSL SHA-256. Windows/MT5 native file and broker integration not yet qualified. No genuine new throughput or profitability measurement is claimed.

## Reproduce

Use the verified WU34 parent source and two received quote fixtures. The original full native owner bytes are regression inputs only.

    python work/lifecycle_population/warm_lifecycle/build_native_journal.py
    TL_WU35_PARENT=/path/to/WU34/May TL_COMPONENT_AT=5075 TL_LIFECYCLE_AT=5075 TL_DOWNSTREAM_AT=5075,7874 TL_WU31_RETEST_PARENT=0 bash recovery/run_wu35_native_journal.sh --received-tape /path/to/may10k.bin --engineering-prefix 10000 --out /path/to/WU35/May
    TL_WU35_PARENT=/path/to/WU34/April TL_COMPONENT_AT=41725 TL_LIFECYCLE_AT=41725 TL_DOWNSTREAM_AT=41725,41765 TL_WU31_RETEST_PARENT=0 bash recovery/run_wu35_native_journal.sh --received-tape /path/to/april45k.bin --engineering-prefix 45000 --out /path/to/WU35/April
    python recovery/wu35_native_qc.py /path/to/WU35/May /path/to/may10k.bin
    python recovery/wu35_native_qc.py /path/to/WU35/April /path/to/april45k.bin
    python recovery/wu35_disk_qc.py /path/to/WU35/May
    python recovery/wu35_disk_qc.py /path/to/WU35/April
    g++ -O2 -std=c++17 recovery/wu35_journal_fixture.cpp -lcrypto -o /tmp/wu35_journal_fixture && /tmp/wu35_journal_fixture

No newly duplicated tick dataset or archived model assets. Files in each delta are checksum-pinned.

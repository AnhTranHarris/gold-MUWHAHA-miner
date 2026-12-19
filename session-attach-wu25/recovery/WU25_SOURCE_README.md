# WU25 — received-stream engineering overlay
Candidate, not the approved default or live broker execution. Apply these source paths over the exact WU24 / WU16 recovery chain. No market data, model binaries, broker accounts or credentials are in this source overlay.

The existing received quote engine selects a frozen model bundle by the first actual timestamp rather than by historical tape filename. The detached fixed-bundle harness accepts chronological little-endian XAUUSD quote records (int64 UTC milliseconds, int32 bid cents, int32 ask cents), using the original callback chain. It validates the input identity, keeps all existing entry authority settings, separates live R99/R61 source projections from historical selected-trade references, and verifies only required frozen inference assets in the affected hold source classes. The archive barrier blocks Python opens of specified historical tape/selection/decision/change files. The barrier is an engineering negative test, not a complete OS sandbox.

Example, with the existing source assets restored:
```bash
TL_DETACHED_RECEIVED=1 TL_DETACHED_DENY_ARCHIVE=1 bash recovery/run_approved_wu16.sh --received-tape /path/to/received.bin --engineering-prefix 15000 --out /path/to/new-run
```
For deterministic simulated recovery, supply `--verify-restart-from /path/to/prior-run` and an identically pinned received tape, configuration and source version. This replays only the current received session from its origin and checks the committed settlement prefix. It does not serialize the C++ engine, rehydrate broker positions or send orders.

HFT08 retains its frozen causal forecasts. Its strict comparator teacher must be supplied from the corresponding observed causal strict-request path; absent a comparable live request, the receiver records missing rather than fabricate a reference or supervised label. This is an explicit remaining learning-path blocker, not a reason to disable HFT08 forecasting.

The January cold-start launcher remains separately qualified. Cross-source-bundle downstream transitions are intentionally rejected until validated. Genuine post-September Coinexx/MT5 data, actual broker-state reconciliation, and full native restart/checkpoint hydration have not yet been qualified.

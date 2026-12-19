# WU39 throughput candidate; 2,000 target not met
Builds on WU38. Same complete April 45,000 received quotes and protected
entry/hold/exit/account configuration. No model, authority, learning state,
ledger limit, or precision setting removed or replaced. Same reporting and QC
scope as WU38. Compiler -O3 -march=native, with no fast-math or FMA contraction.
The native event packet computes four separate B/D original coefficient banks,
using NumPy's identical OpenBLAS GEMV implementation and exact basis, clipping,
probability normalization and directional forecasts; original recipient-specific
states are forwarded to original paths when not the matching frozen bank.
See WU39_THROUGHPUT_RECEIPT.json. Fixture checks 619,632 exact forecast
coordinates on 2648 events, using all eight nonempty frozen folds. Candidate
processed 16120 event packets / 64480 predictions, 575.87 warm and 432.74
end-to-end quotes/sec, 122 entries and 121 settled trades. 17 native arrays,
trade journal and full report rows matched WU38 exactly.
Rebuild from WU38 ancestors:
  python work/lifecycle_population/warm_lifecycle/build_wu39.py
  bash recovery/run_wu39_forecast_candidate.sh [WU37 received replay arguments]
Same benchmark flags as WU38. Test isolated kernel with
  python recovery/wu39_forecast_fixture.py
Run recovery/wu38_speed_qc.py against WU38 and candidate full replay.
Host-specific build is not an MT5 deployment binary; rebuild on destination.
Forecast candidate requires NumPy bundled OpenBLAS ILP64 ABI as tested.
Do not promote as target-qualified. No tick data or giant report copies.

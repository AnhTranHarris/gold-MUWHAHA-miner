# WU26 — received strict comparator and bounded native recovery witness

Additive candidate over WU25 (parent commit ffd24c9984c76e6dbc7fb654bbcaa9e8c271076d). Non-detached approved WU16 is unchanged. Source overlay only; requires the previously restored engine, original frozen source assets, and an independently acquired chronological received quote tape.

- Reconstruct HFT08 strict-reference observations through the original H01 ridge joint, H03 ordered initial, H06R4C Fibonacci harvest, 4S ledger-race profit and 4X ledger-profit policies. Frozen model source manifests are pinned in the restart scope; no archived selected trade schedules, decision arrays or traces enter the comparator.
- Keep forecasts independent of comparison labels. The received comparator records its observation frontier; settlement-prefix censoring prevents learning from a target not known when the Actual position settled. Matured diagnostic comparisons have no native execution authority.
- When the original 4X profit gate is open, spool compact causal R99 trace coordinates on disk for research-only comparison; this is separate from the rolling two-minute operational ledger. No raw quote copy or archived trace input.
- A bounded C++ ABI exports native position identity, actual open position/order state, quote watermark and account coordinates at durable committed frontiers. This is a recovery witness, NOT complete native-state serialization.
- Restart remains a verified replay of the identical received tape and source/model scope, with exact position and account witness checks. The broker reconciliation function is read-only and fails closed on missing or mismatched independently confirmed tickets, order state, position identity, account balance, or stale observations. No broker authority is enabled.

Build the new native overlay (on the restored workspace):
```bash
python work/lifecycle_population/warm_lifecycle/build_recovery_boundary.py
```
Run the candidate:
```bash
bash recovery/run_wu26_received_candidate.sh --received-tape /path/to/received.bin --engineering-prefix 10000 --out /path/to/run
```
Replay verification: repeat with identical settings and tape, add `--verify-restart-from /path/to/run`, and select a new output directory. The quote tape representation is little-endian structured rows (UTC milliseconds int64, bid cents int32, ask cents int32).

Native restore without replay, authenticated MT5 broker reconciliation, cross-bundle transitions and genuine post-September testing remain promotion blockers. The new code must not be interpreted as live-demo readiness or a guarantee of profitability.

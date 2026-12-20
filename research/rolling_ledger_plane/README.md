# Rolling Trade Evidence Plane + inherited R03 governor (2026-12-20)
Parent: carson/triple-ledger-event-policy-plane, d6d2f38fa94cc30c530b1f223130b4b8c927139d.

## Design
All three operational trade ledgers have a **hard 120,000 ms entry-anchor age cap**, including event-count windows. They expire on each received quote; the exact 120,000 ms boundary is retained, and a record one millisecond older is not visible. Absolute fill ordinals are stable, but the resident deque and sparse ID dictionary do not grow with elapsed history. Profit and loss retain their distinct BUY/SELL extrema, strict maturity, persistence, executable-delay mathematics and actual realized cash qualification. Long quote gaps censor outcomes under the inherited rules before expiry.

Report-only data are streamed to anonymous local disk files and can be read by reporting ABI after finalization, not by causal inference. An unsettled retired position retains only its order identity and archive offset for a late broker settlement. Late settlement patches the report without reviving expired intelligence. This disk storage is a research/reporting facility, not an operational lookback; the downstream MT5 trade history will own reporting in the final EA.

The shared AOVL economic record store uses the same rolling frontier and one physical record per fill. The six independent BUY/SELL recipients and directed cooperative edges refer to its IDs, not separate bulk economic copies. Expired IDs are compacted only when the shared window moves. Archived economic records are exposed only through the finalized report API. Python R99 receives only the current active evidence and advances past retired IDs; no replay/reconstruction of prior trades. Historical per-lane evidence enumeration is now a live-window API; offline researchers must use the finalized record/report export, not treat archived rows as live evidence.

R03: verified byte-identical original governor header (SHA256 b88ea0089624bf881e5199fccec93125b5437dc273b3cb98572e2503ed19f1ac). The previous paired harness set mode 3 (fixed units/slots), while mode 2 is the actual original capital-tier admission. The explicit TL_R03_GOVERNOR=1 experiment selects mode 2 in both native producer and paired recipient with the existing broker session calendar. At the $500 research start it means 0.01 lot and one open position. The actual original tiers, balance, margin, session controls and open-order accounting remain unchanged. Prediction opportunities are not suppressed by the governor. Entry or downstream prediction models are not refitted. The 2026 calendar is the current historical research input; eventual MT5 must supply the applicable broker session calendar for its live date, not a historical date requirement.

## Reproduce
Restore the protected runtime and sibling source packs from the parent branch and Drive. No WU dependency. No duplicated market quotes or model assets.
```sh
export TL_INHERITED_RUNTIME=/absolute/path/to/triple_ledger_cumulative
# add original dependency directories and TL_INHERITED_RUNTIME to PYTHONPATH
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
bash build.sh "$TL_INHERITED_RUNTIME"
python build_driver.py
TL_EVENT_UNION_NATIVE=1 TL_GEOMETRY_CAP=1 python run.py --n 30000 --chunk 317 --tag rolling_final30k
TL_EVENT_UNION_NATIVE=1 TL_GEOMETRY_CAP=1 TL_R03_GOVERNOR=1 python run.py --n 90000 --chunk 317 --tag rolling_final_r03_90k
python grade.py
```
The build overlays are temporary; protected headers and original binaries are restored. Two candidate binaries are generated independently; old checkpoints remain unchanged. test_rolling.cpp is the 10,000-fill strict-boundary/gap/late-settlement/clone stress check. Generate headers with install.py and compile with the generated parent/dual and parent/third_ledger include paths. Grade JSON distinguishes pre-derived-record v1 tests from the final v2 tests; exact parity is only against matching governance and geometry configurations.

## Scope
This is a candidate for bounded ledger/recipient storage and correct admission, not evidence of 30k end-to-end throughput, training completion, profitability, or full arbitrary-date walk-forward viability. The source catalog/separate source producer still retains source-probe and feature archives and invokes Python; these are not the three trade ledgers. The paired harness has two execution research lanes plus a source producer, not a single integrated MT5 account execution owner. Native recipient throughput excluding source wait is not the complete runtime throughput. The next major redesign is a single execution owner that publishes actual fills/settlements across source and downstream using one causally shared event plane; do not independently reimplement or simplify specialists, and do not suppress opportunity generation to manufacture throughput.

# Triple Ledger source-owned chronological evidence delivery (2026-12-20)

Parent commit: `d6c7752036c4531641ca3b6fa32ff4a01f8493e7`; parent ZIP SHA-256: `7bada6c243424fe3fe922bef5f3646e15fb8e2d149f4b0888c0d5c09681e6828`.
This is a connected native research candidate, not a live EA qualification or a profitability claim.

## Architecture and causal contracts

- The native source connection owns cancellable chronological agendas. Each issued identity has at most one deadline, with explicitly separate next-received-quote fills, actual quote-sensitive movement, and gap-sensitive pre-trigger clocks. Readiness is deduplicated and sorted by the original absolute identity. A source gap immediately expires unresolved transitions according to their inherited rules; an already triggered next-quote fill is not suppressed. Strict >15/30-second witnesses are due at +15001/+30001 ms; the 32-second teacher embargo is inclusive. No sampling or quote skipping.
- V5 transition clocks retain independent 1s, 3s and movement trigger logic, feature heads, score thresholds, next-quote fills, path validity, and all source rows. V8 retains the separate 100/250/500 ms delayed stress branches. V9 and V10 frame maturity share the immutable path witness and maintain separate output packets. V11 independent event teachers retain fill and teacher frontier, original identity order and model-family reset.
- The existing native ProbeAgenda already delivered maturities rather than scanning all pending probes. Its actual expensive work was duplicated label traversal and whole-prefix copying. The new zero-copy packet calculates R1's separate BUY/SELL 12-value labels (including the longest positive episode), R3's separate timer/next-tick capture arms and exits, and V4's 15/30-second paths in the same chronological traversal. The original labels, execution callback, and V4 path function are invoked only in diagnostic mode for exact equality including NaNs. Independent true and shadow ledgers are unchanged. Existing path plane for V9/V10/V12/V16 remains.
- V16's parent R64/R61 offer consumes only its two required fields directly; its V4 source offer uses the latest canonical probe identity. The full V16 record is constructed only after a nonempty source union. No changes to the nine source bits, side masks, parent identities, policy heads or thresholds.
- No new raw historical archives or model fitting. The inherited strict 120-second ledger cap, finite adaptation books, prior V17 125-second counterfactual exception and remaining V18/V19–V21 finite-horizon work are unchanged. Genuine market clocks, trade lifecycle, accounting and economic risk controls remain quote sensitive.

## Rebuild and QC

From the sealed bundle, after installing the pinned requirements:
```bash
python lineage/chronological_delivery/build.py PRIVATE_STAGE --runtime PROTECTED_RUNTIME
cp PRIVATE_STAGE/engine_aovl_native_retention.so candidate/engine_aovl_historical_independence.so
python seal_candidate.py
g++ -O2 -std=c++17 lineage/chronological_delivery/test_agenda.cpp -o /tmp/tl_agenda_test
/tmp/tl_agenda_test
python restore_and_run.py --runtime PROTECTED_RUNTIME --work FRESH_WORK --tag replay --check
```
The first command reconstructs inherited generated support in private staging and compiles only the final overlay. No protected source modification. Do not use diagnostic throughput as production throughput. Receipt: `receipts/chronological_delivery_receipt.json`.

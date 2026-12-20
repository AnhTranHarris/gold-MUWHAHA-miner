# R62 and V13 finite causal adaptation

Parent: 28816cd284ef73a869a7f7957c33c7f330c4b54c. This is an intentionally different adaptive evidence kernel, not a replacement of directional and formation/session specialists with a universal policy.

## Contract
- One hard hour from original source fill timestamp. At age >= 3,600,000 ms, that evidence contributes exactly zero to a new authorized specialist decision. Labels arriving after expiry cannot resurrect it. No later event can rewrite a decision. Existing rolling 120-second trading-ledger cap and separate teacher maturity obligations remain.
- Preserve the 30-minute inherited half-life **inside** that hour, original R62 group/side correction, V13 formation/session/side residuals, score coefficients, thresholds, policies and reservation authorities. Do not blend BUY and SELL, forward-fill missing labels, fit parameters, or activate a future model.
- Each adaptive book maintains lazy per-cell decayed sums plus one chronological min-heap of compact expiry contributions (R62 64 bytes; V13 56 bytes). An impulse records only the sufficient statistics at its expiry and cell identity, never the raw tick path, feature vector or trading record. Insert and expiry O(log W); reads O(1) plus due expiries, with exact zero when a cell empties. W is the number of eligible contributions inside the finite window, not a fixed number of trades. Allocation capacity can retain high-water storage; active contributions cannot exceed the horizon.
- Delayed teachers affect only a later causally authorized decision and expire by original fill time. V13 handles matured-after-due evidence once, rather than silently ignoring it. R62 and V13 keep their distinct adaptive decision math. An older decision may indirectly affect subsequent actions and observations; finite direct evidence is not mathematical independence from all prior actions.
- V13 fixed policies need no adaptive book and share one source teacher identity store. All 22 route decision/reservation states remain independent (20 fixed and 2 adaptive). Two adaptive policy tickets retain only their necessary transient predictors until maturity. Duplicate teacher IDs fail closed.
- Legacy runtime libraries and former receipts remain for rollback and differential tests, not selectable alternate evidence paths in the new operational candidate. The inherited external authorization, teacher obligations, and source ownership are unchanged.

## QC
Run `python test_finite.py` and `python test_batch.py` with pinned dependencies; legacy V13 library must be present for differential checks. To repeat the isolated native timing benchmark:
```bash
g++ -std=c++17 -O3 -DNDEBUG benchmark_v13.cpp -ldl -o /tmp/tl_v13_benchmark
/tmp/tl_v13_benchmark "$(pwd)"
```
The benchmark performs 200,000 synthetic opportunities per implementation per round, five rounds; it is not full quote processing or profitability. Finite-independent and fused policy outputs agree in randomized 220,000-output tests.
See ../../receipts/finite_adaptation_receipt.json for exact hashes, integrated scores, sample scope, and limitations. New candidate is not promoted to live or MT5. Rebuilding native objects changes pins: reseal deliberately after review, never bypass manifest.

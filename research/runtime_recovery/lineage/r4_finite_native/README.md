# R4 — finite native directional adaptive memory
Parent checkpoint: b145a1104bda7b7bb6430cd15094cd67ad1c14a8. Parent Drive archive SHA256: 969dadddf795e4f2645a9e00ac6a05b04e94177d930989720f817901e8b8a9b6.

## Behavioral contract
- Direct source-owned teaching: one canonical received Probe supplies the original R4 features, qualified side-specific R1 peak outcome and R3 net economic result exactly once at its strict received path maturity (>30 seconds after source fill). Invalid, late, and duplicate events cannot create added state.
- Two independent directional geometries, all four original nested cell levels, three original exponential time weightings, original target transforms and original frozen-tree score fusion are retained. No universal decision policy or retraining.
- Direct influence is strictly finite: only source fills with age <3600000 ms are eligible, and a teacher first delivered after that cut is discarded. The slow original time constant remains 7200000 ms as a weighting shape **inside** the truncated window, not as a memory horizon. The exact expiry timestamp is used for subtraction even across a long quote outage.
- Every admitted source event contributes to all its clock/cell aggregates once. A compact 72-byte impulse carries the exact keyed contributions needed to subtract it at expiry, then is destroyed. There is no raw R4 teaching archive, no historical feature lookup, no count-window reserve, no history replay, no static process-wide adaptive bank, and no historical rollback chain.
- Only live cell moments and the cells touched on the current quote retain a preceding-quote view. Older or future queries fail closed; current/preceding reads never rewind the state. The frozen inference bank accepts only the finite-score ABI sentinel (-4) with null historical payload pointers. The old native bank_memory symbol is removed.
- The four levels pack precisely 1+9+81+243 cells per clock/side, not four independent 243-cell arrays. Active records are limited by source event rate and the time horizon, not by test length.

## Build and verify
Use the same private stage reconstruction as the parent: run `python lineage/source_heads/build_finite678.py RUNTIME PARENT_STAGE`, then `python lineage/r4_finite_native/install.py PARENT_STAGE NEW_STAGE`. The installer overlays the authenticated final parent Frame/Probe header plus the finite R4 book and compiles a private source owner. Copy the resulting `NEW_STAGE/engine_aovl_native_retention.so` to `candidate/engine_aovl_historical_independence.so`. Rebuild the resident score bank with:
```bash
g++ -O3 -std=c++20 -ffp-contract=off -shared -fPIC lineage/resident_inference/bank.cpp -ldl -o lineage/resident_inference/bank.so
g++ -O2 -std=c++17 -ffp-contract=off lineage/r4_finite_native/test_r4.cpp -o /tmp/r4_test
/tmp/r4_test
```
Never overlay the inherited runtime. Run only through the sealed restore entrypoint; both new binary components are required together. The original kernel and full parent artifact remain on the parent Git branch/Drive archive for rollback.

## QC limitations
This is a deliberate behavioral redesign after the first source-fill hour, not whole-run equivalence to the old infinite-tail R4 policy. Direct source age is bounded; indirect effects of earlier causal decisions on other inherited policies or account state are not claimed to disappear. The existing R4 weights were retained and no model fitting or future-label access was introduced. The independent direct-sum oracle needs synthetic history for testing only; there is no diagnostic historical fallback in the connected owner. Other inherited specialists and historical event structures are not redesigned by this checkpoint. End-to-end 30k qps target, full-population independent walk-forward survival and MT5 deployment remain unqualified. See receipts/r4_finite_receipt.json for exact measured results.

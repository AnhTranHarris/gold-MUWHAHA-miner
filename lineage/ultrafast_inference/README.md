# Ultra-fast cooperative inference and reversible adaptation — 2026-12-24

**Unpromoted research checkpoint.** Full inherited development plane remains default; model parameters and independent BUY/SELL/actual/maximum-profit/maximum-loss authorities are preserved. 300,000 quotes/s is a stretch engineering target, with 30,000 quotes/s as the intermediate gate. Throughput is not profitability.

## Structural changes
- A source-owned broad chronological time directory stores one ordinal per 64ms bucket for an authorized 420-second broad sampling horizon (8192 fixed entries, 65,584 bytes including metadata); it does not retain another quote tape. The broad V7 and V11 grids use one immutable merged offset plan: 256 requested time addresses reduce to 179 unique lookups. Exact predecessor selection, equal times and hard gaps are preserved, including the original market view's lower-index clamp. The legacy geometry calculations remain available for comparison. Market-state metadata is separate from the 120-second/1,200-quote trading ledger.
- Native broad inference transposes each frozen linear head's coefficients once and evaluates 16 independent outputs in feature-major order, preserving double accumulation for every output. Runtime AVX2 selection and portable fallback; no FMA, reassociation or compacted replacement model. Original legacy economic forest and active native reciprocal route are unchanged.
- V17 structural and regime heads now traverse identical per-side basis vectors once for both frozen modes, including independently accumulated value-state prefixes, independent directional heads and the original seven value states. V19 and V20's already prepared matrices now use resident fixed-width/SIMD accumulators. V21 uses the same exact kernel where applicable; no change to its independent prototype and forest authority. The fixed-width portable fallback is independently tested, relevant to older CPUs without AVX2.
- V11's fixed seeded hash matrix is prepared once. Independent native ridge, grammar, R46 student and meta inference use AVX2 lane accumulators preserving the original reduction tree; the Python scalar geometry/basis bridge remains. **Do not replace the active V11 finite owner with the older stateless sliding-prefix router.** The rejected experiment is not shipped.
- V9–V11 preview no longer copies entire vectors of finite-time adaptive evidence cells. It saves exact aggregates, logical expiry cursors, length and mutable tail, postpones physical expiry compaction only during speculative evaluation, and rolls back in reverse order. Original finite horizon, actual commits and side-specific policy decisions remain. One reusable scratch vector contains fixed-size snapshots only, never entire prior bins; capacity reflects maximum simultaneously touched cells, not replay length. Age/expiry is chronological, not artificial reset.

## Rebuild and reproduce
From the root of this sealed archive; use the pinned CPython 3.12 requirements and protected runtime. Model bank and inherited input pins are unchanged. All C++ builds use -O3 -ffp-contract=off. No need to download or rebuild source quote data.

    python lineage/single_execution_owner/build_owner.py
    g++ -O3 -std=c++17 -ffp-contract=off -fPIC -shared lineage/finite_policy_owner/routes.cpp -o candidate/finite_routes.so
    (cd lineage/native_source_graph && g++ -O3 -ffp-contract=off -std=c++17 -shared -fPIC graph.cpp v18_memory_bounded.cpp v18_finite.cpp -o source_graph.so)
    g++ -O3 -ffp-contract=off -std=c++17 -Wall -Wextra -Werror -shared -fPIC lineage/v11_compact_analog/compact.cpp -o lineage/v11_compact_analog/compact.so
    python lineage/ultrafast_owner/seal.py
    TL_OWNER_PHASE_PROFILE=1 TL_UPSTREAM_PROFILE=1 python restore_and_run.py --runtime /protected/triple_ledger_cumulative --work /fresh/replay --n 450000 --tag candidate450

Use --operational-witness on both matched 90k runs to compare bounded stream checksums without persisting records. Explicit --source-plane serving is an independent deployment-path replay only: V17–V21 have no authenticated active order consumer yet, and their complete development plane remains available and unchanged by default.

Reproduce the broad oracle in parent and candidate using test_broad.cpp, the V11 and graph independent libraries with test_v11.py PARENT PROTECTED_RUNTIME and test_graph.py PARENT, and reversible cells with g++ -O3 -std=c++17 -ffp-contract=off -I PARENT/lineage/finite_policy_owner lineage/ultrafast_owner/test_cells.cpp -o test_cells. Run test_route_long.py PROTECTED_RUNTIME PARENT CANDIDATE for the active finite-route ABI, including multi-hour gaps. No numerical approximation tolerance is needed for the compared packets or policy outputs. The standalone broad test uses the same real tape and model banks; full engine comparisons use the default September offset 5015135, chunk 317, matched flags.

## Next structural work
1. The remaining bottleneck is not one specialist alone. Whole-owner phases and specialist timers do not account for all replay-stage wall time; audit activation/exchange of legacy execution globals, duplicate paired state transitions, producer-to-owner processing, and overlapping quote sensor clocks. Preserve independent actual and hypothetical state; merge only mathematically identical work.
2. Move V11's remaining scalar Python feature preparation and other host boundaries to a verified native packet owner; do not use the old router or compromise original hash/direction semantics.
3. Build a separately compiled, one-way matured-event training consumer: send the actual, positive-reference, destructive-reference, independent BUY/SELL and downstream counterfactual labels exactly once when causally mature, with explicit feature/target identity and frozen model family; use bounded training state and no retrospective runtime query archive. Train inherited specialist objectives, not a general-purpose classifier. Authorize validated V17–V21 outputs only after causal held-out evaluation; allow no in-replay fitting in the frozen trading runtime.
4. Full-population and synthetic burst tests, per-CPU sustained throughput and memory plateau gates, actual economic survival, and single MT5 EA qualification are still outstanding.

See receipts/ultrafast_cooperative_inference_receipt.json for measured performance, actual parity, test counts, stress and known limits. No trading policy was promoted, no new model was fitted, no money-management settings were altered.

## Verified archived artifacts
Full binary checkpoint: https://drive.google.com/file/d/1Egd7rf0m6m2CBoEkIRWc6gunaWcxuezO/view
SHA-256 (download verified): 3744e26888645256e9abcf0643ade803c42498f44eb8237c45b17b2cc491c15c
Parent archive SHA-256: c1d726b91b3b7bf1298e6f68c1ef06590630996f6743c265f1be30cab647cb0f
Apply source_changes.patch to the unpacked parent checkpoint, not the default trading branch. Build the changed native artifacts and seal. The receipt contains all matched benchmark outcomes and limitations. No operational trading or model promotion was authorized.

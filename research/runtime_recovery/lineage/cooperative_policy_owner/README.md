# Cooperative V17–V21 chronological policy and paired sensing redesign
Predecessor commit: 739a9c49df033310f168980e8c45f87193dbbabf.
Predecessor sealed archive SHA-256: 143033ab28ba3740977b39c0e85f67b58861abc81e9d0a5cd34f123c4b58e34e.

## Native execution contract
- One source-owned received-prefix transition (one month calculation, one quote frontier, immutable prior and received views), replacing five independent quote-view transitions. The source V17 label agenda is the only V18 maturity trigger; V18 enters inference/evidence delivery only on a new issued or matured V17 record. V18 still advances its authorization frontier every quote. No new quote copies or raw archives.
- V17 reuses the identical capped final 1h regime window (the uncapped reference remains available; both original output coordinates are emitted). V19 stages 1 and 2 use separate chronological FIFO deadline queues rather than rescanning all waiting anchors twice. Chronological decisions and received-time deadlines remain inclusive exactly as inherited. V19 computes common 64-coordinate bar/flow packet once per stage-event quote; V20 computes common 72-coordinate hazard packet once. V19 and V20 share one three-clock Flow transition, deferred until both consume the previous-quote state. Preserve all original independent policy matrices, expert features, admission rules, and maturity limits.
- V17 frozen value heads: compute the common 211-coordinate projection once per side and mode, reuse for each of the seven reservation states, then apply the original 58 state-specific coordinates in order. V17 branch simulation terminates only at equivalent slot states, with an integer-in-float bound proving that the skipped equal contributions cannot alter accumulation. If not safe, the complete original suffix executes. V21 immutable prototype squared norms are generated once per bank, not recalculated across opportunities.
- Paired downstream HG42 market sensing now shares one chronological state (12 time windows, fast revision state and 180+80 feature publication). Both lanes consume the exact same prior-quote sensor packet before accepting the current quote. Advance the common sensor once, after both independent lane transitions. The actual and corrective order, balance, release, risk and ledger authorities remain independent; no sharing of unequal path or economic states. Once attached, individual stepping fails closed rather than mutating a shared frontier out of order.
- Scope: existing 120s ledger and specialist evidence contracts inherited, including V17/other previously disclosed 125s counterfactual exceptions. V19/V20/V21 long-lived decayed market state and V20 outcome statistics/V21 duration statistics are **not** newly finite in this checkpoint. Remaining paired economic/ledger transitions and the resident replay adapter are not eliminated. This is a research runtime, not an MT5 EA or a profitability/walk-forward qualification.

## Reproduce
From archive root, with protected source and pinned dependencies restored:
```sh
python lineage/chronological_delivery/build.py /tmp/tl_policy_src --runtime PROTECTED_RUNTIME
python lineage/cooperative_policy_owner/rebuild_execution.py PROTECTED_RUNTIME /tmp/tl_policy_exec
# copy the two generated binaries to candidate/engine_aovl_historical_independence.so
# and execution/engine_native_trailing_owner.so, respectively. Update only the
# approved execution artifact SHA-256 in owner_catalog.json; frozen model pins stay.
(cd lineage/native_source_graph && g++ -O3 -ffp-contract=off -std=c++17 -shared -fPIC graph.cpp v18_memory_bounded.cpp v18_finite.cpp -o source_graph.so)
python seal_candidate.py
python restore_and_run.py --runtime PROTECTED_RUNTIME --work /tmp/tl_policy_test --offset 5015135 --n 90000 --chunk 317 --tag test
```

For QC only, copy both archives into independent temporary bundles, run
`python lineage/cooperative_policy_owner/build_audit.py COPIED_BUNDLE`, then compare the nine `POLICY_WITNESS` checksum/count pairs emitted by identical authentic replays. These cover native V17/V18/V19/V20/V21 inputs, score outputs, policy offers and priorities, V17/V18 teacher callbacks and V21 target transformation. They do not independently hash every internal admission or the V19/V20 retained teacher fields. The 25 final output bytes per replay additionally compare the actual/corrective orders, books, projections and diagnostic outputs. See receipts/cooperative_policy_owner_receipt.json.

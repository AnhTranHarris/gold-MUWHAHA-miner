# Cooperative source event owner — 2026-12-20

Parent: verified R4 finite native checkpoint, Git `39c9d329ccb9a5e89f3a9a9064a9ec76d2160427`, archive SHA256 `05f8d31d5c922fd770ccffbd58b0988335f9df7706287fefa218487fa57357c6`.

## Redesign
- V11 event source and V17–V21 no longer publish identical input identities six times and identical matured identities thirty times (six own, 24 directed peer routes). The shared per-specialist identity stream preserves each receiver's original authorization and strict maturity cutoffs. All counts are logical absolute ordinals; expired reads reject instead of rebuilding history.
- V11 event rows and mature identities now use bounded chronological storage. Event union consumes each source identity exactly once. V8 delayed grade and V11 event grade use the sealed V12-compatible 30-second witness fields, including the original -100000 floor and strict gap/closure rule. No specialist heads, policies, grade signs or ledger routing are merged.
- V17–V21 completed native feature and maturity rows are retired after the 120-second source-fill window, on the stable preceding-quote frontier, after all source/execution consumers. V17 is an explicit exception: its inherited 90-second counterfactual branch plus 32-second maturity has a 125-second decision deadline; preserve the branch and add a 2-second delivered-teacher receipt grace, rather than silently deleting it. This is not ledger retention.
- V19 gap prefixes retain only 16 quote ordinals; V20 retains the 1,025 prefix values required by its longest 1,024-quote geometry. V19–V21 admission sets expire by received event time; forward-only consumer positions remain absolute. V21 reverse source indices are removed when their row retires. No daily backtest-dependent file read in the owner.
- V17's inner native branch bank now stores only pending compact branch packets, discarding each after its final branch is evaluated. V18's inner bank preserves its independent probe and ten cohort states but compacts consumed raw prefixes using absolute cursors and a 64-row amortized trim; this retains only pending suffix plus a small consumed buffer, not an entire month. Its prior weighting and numeric order are unchanged. The three pending buffers are not merged because their decision membership differs.
- The V19–V21 inherited hazard/flow/renewal decays and V18 cohort/probe aggregate decay are not finite-source-age redesigns in this checkpoint. The old calendar-specific frozen model availability constraints remain external to this change. Neither the 125-second V17 teaching exception nor those decays implies an extension to the two-minute Triple Ledger holding/retention contract.

## Build and verification
Reconstruct the authenticated private stage:
```bash
python lineage/source_heads/build_finite678.py RUNTIME PRIVATE_STAGE
python lineage/cooperative_event_owner/install.py PRIVATE_STAGE NEW_STAGE
cp NEW_STAGE/engine_aovl_native_retention.so candidate/engine_aovl_historical_independence.so
g++ -O3 -ffp-contract=off -std=c++17 -shared -fPIC lineage/native_source_graph/graph.cpp lineage/native_source_graph/v18_memory_bounded.cpp -o lineage/native_source_graph/source_graph.so
```
Do not alter the protected inherited runtime or overwrite the prior checkpoint. The source graph model archive remains identical to the parent. Test peak fields against both prior native scanner libraries with `test_peaks.cpp`. The expanded native lane QC validates six input lanes and all thirty teacher routes, exact packet bytes, retired identity rejection and strict maturity. Run the sealed restore entrypoint with the original protected dependencies and authentic quote tape, as in the parent instructions. See the receipt for performance and limits. No live qualification, no full-population claim, no trading profitability claim.

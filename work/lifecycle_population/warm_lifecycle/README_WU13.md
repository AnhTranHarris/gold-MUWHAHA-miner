# WU13 — Native received-frontier dependency groups

This engineering candidate extends WU08 with native packet preparation and
same-frontier callback grouping for V19, V20 (the actual R132 receiver), and
V21 (the original R145 receiver). The existing inherited WU08 path is always
available; neither the model nor policy graph has been replaced.

- V19 shares the 64 current-frontier bar/flow features, retaining eight
  anchor-specific features.
- V20 shares 72 hazard features at the same decision frontier; all 84
  origin-regime features, 104 passage features and native trials keep their
  original origin and row identity.
- V21 reuses the original V18 96-feature morphology packet when origin,
  fill and month agree. Otherwise the original computation executes.
- Call packets are built from C++ received state only, original callbacks
  execute in their original row order with the same owners and state, and
  original stage admissions, pending witnesses, and maturity happen at
  their original frontier. No new trade logic, prediction authority, or
  historical trade cache, and no decimal rounding.
- Geometry verification independently recomputes the original features
  and rejects any bit mismatch. The ordinary benchmark does not double
  compute them. A binding identity guard prevents accidental owner
  substitution; the ABI and mismatched geometry fixture are separate.
- This is opt-in and scoped to the protected WU08 configuration; no
  experimental WU09–WU12 flags are required.

## Reproduce

Restore the prior chain from Google Drive and build:
```bash
python work/lifecycle_population/warm_lifecycle/build_dependency_groups.py
g++ -O2 -std=c++17 work/lifecycle_population/warm_lifecycle/test_dependency_groups.cpp -o /tmp/tl_group_fixture
/tmp/tl_group_fixture
bash recovery/wu13_bench.sh wu13_control 0 0
bash recovery/wu13_bench.sh wu13_verify 1 1
bash recovery/wu13_bench.sh wu13_candidate 1 0
bash recovery/wu13_bench.sh wu13_candidate_repeat 1 0
bash recovery/wu13_bench.sh wu13_control_repeat 0 0
python recovery/wu13_finalize.py
```
These fixed real Coinexx quote replays are engineering parity and speed
tests, not trading-performance training, full-population testing or
walk-forward validation. The measured approval decision is recorded in
QC_20261218_WU13.json. The approved WU08 path is recoverable using the same
runner with TL_DEP_GROUPS=0; TL_DEP_GROUPS=1 selects WU13; TL_DEP_VERIFY=1
enables independent geometry checks. All flags enter restart scope.

## Next focused opportunity

V13, V14, V15 and V17 each invoke the same hgaovl12::peak 30-second
bid/ask cash witness at matured frontiers. The active WU08 overlay already
uses zero-copy quote views for V13/V14/V15, but still scans the path
independently. The candidate for the
next work unit is a shared bounded matured-witness service (identical
fill, first post-window quote, gap validity, cost and quote source), never
an early label or a shared learner. Preserve each specialist's time gate,
counterfactual paths and independent learning state. Different witness
domains must still execute separately. Do not conflate the observed
redundancy with a verified speed gain.

## Approval

WU13 is engineering-qualified on the two protected sequential timing pairs
and exact-output checks. Use `bash recovery/run_approved_wu13.sh` with the
original monthly runner arguments to select the approved configuration
explicitly. This wrapper does not start any replay without arguments or
modify financial parameters. WU08 remains the default of the general
launcher to preserve the rollback path.

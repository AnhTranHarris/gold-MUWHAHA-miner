# Cooperative source-computation optimization: V15, V16, V18–V20

Parent: 4413604b74eabd382dbd1e250b5f42c4116cc769. Additive engineering candidate,
not a replacement trading policy. Preserve the full current inherited runtime,
its independent side-specific mechanisms, and 120-second operational window.
No new market fitting, policy calibration, authority/weight change, trade exit,
or shadow-teacher change. The established raw Coinexx quote tapes are referenced
in place and not added to this checkpoint.

- V15: pack the original 173-term BUY and SELL feature vectors and cohort indices
  in one compiled call; reuse identical frozen matrix products within the
  current event. No shared side-specific coefficients. Keep cohort adjustment.
  Teacher restricts iteration to the original 90-second inclusive upper bound
  without copying the entire remaining offer list; original maturity assertion
  and realized counterfactual calculations remain in force.
- V16: one native boundary call for both schedules and their 16 original
  admission/correction lanes, plus the existing fixed-parent and policy-branch
  states. Reuses the exact original v16_step and v16_parent_step algorithms.
  Existing R99 recipient, true provenance, branch witness and regime learning
  remain unchanged. Thresholds/fallback arrays are immutable per frozen bundle.
- V18: pack the same 342 features without a full intermediate column-stack;
  reuse immutable January cold-head outputs (copy on return). Preserve the
  original cohort/probe state and the later-bundle neural heads.
- V19: preserve normalized and nonlinear Fourier inputs, pack all original
  122/294 basis elements in native code, and directly pack received geometry.
  The original calibrated heads, gate/transition predictions and stage states
  are retained.
- V20: directly assemble the unchanged nonlinear basis, preserving separate
  per-head normalization and weights. Reuse only constant January calibration
  outputs; passage activation is still evaluated. Patch the R132-bound V20
  instance as well as the main source instance.

The original code, launchers, and kernels are retained as independent oracles
and rollback points. No fast-math or fused floating-point contraction.
The native packing functions are internal to this pinned runner; they are
not an arbitrary-input ABI. Qualification uses real quote replay for January
and captured feature fixtures for all nine frozen bundles; fixture stages
include varied BUY/SELL/absent parent combinations. No claim of walk-forward
profitability or later-month execution qualification is made.

## Reproduce

From work/lifecycle_population, on a restored parent checkpoint:

    g++ -O2 -fPIC -shared -fno-fast-math -ffp-contract=off -I../runtime/triple_ledger_cumulative coop_compute/native.cpp -o coop_compute/native.so
    python coop_compute/test_fixtures.py
    TL_SOURCE_TRACE=1 TL_COOP_PARITY=1 bash coop_compute/launch.sh january /absolute/new/qc30k --prefix 30000
    bash policy_routes/launch.sh january /absolute/new/parent100k --prefix 100000
    bash coop_compute/launch.sh january /absolute/new/candidate100k --prefix 100000
    python coop_compute/bench_components.py
    python coop_compute/qualify.py

See qualification.json for the measured outcomes. The launcher deliberately
retains the existing January engineering guard; expanding chronological
evaluation to February–September requires qualifying the protected monthly
runner, rather than claiming the later frozen-model fixtures are account
replays.

The isolated component benchmark shows V18 bundle 9 is slightly slower in this
single measurement; it is not evidence of a later-bundle speed gain. The
whole-run 100k measurement improves, and all tested outputs are exact.

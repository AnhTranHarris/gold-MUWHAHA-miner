# WU09 — current-event feature packets, exact owned inference, and V13 route delivery

Parent: WU08 commit ac673caf213a23723b7aa6c49a5806f13dd87781. The full checksum-pinned WU08 recovery chain was restored from the preceding Drive delta after an execution host reset. No raw quote copies, model refitting, future-label access, new threshold or new trade authority. Maintain the established 120-second operational ledger, all inherited entry and downstream protection, and separate BUY/SELL, Actual/maximum-profit/maximum-loss source logic. WU08 report codec remains disabled.

## Engineering changes

- **V12:** new C++17 geometry packet uses original side-dependent raw feature transforms, original NumPy tanh on the original shapes, and direct independent 161-field basis packing. Raw arithmetic preserves floating-point operation order, including signed zero. No model product is removed. Flatten intermediate schedule/path stacks into the final original feature output.
- **V13/V14:** keep WU06 formation geometry and independent side predictors, including prior formation reuse and empty-group elimination. Extend the *existing* source-pinned adapters by flattening intermediate output stacks into the final pack. V14 reuses the original cash transform within a side/schedule. No duplicate alternative geometry implementation remains in the production candidate.
- **V16:** native one-event 7-state feature packet per side, reused across the two original schedules. All independent original Actual, virtual, correction, direct-state and tree calls remain, with the same model weights and per-state scoring arithmetic. Reuse the gathered feature row for the corresponding independent tree and matrix product. State-independent Actual/virtual score terms are computed once per schedule/side, in exactly the original arithmetic order.
- **V16 provenance:** actual operational V16 is a subclass using the frozen mask adapter; only the original inner static method is compiled. The pinned historical signed mask conversion is applied unchanged, including ninth-source membership and rejection of an empty native union. The corrected native source domain is never substituted into historical weights.
- **V13 route transmission:** the original float64 production policy message is converted exactly once for its required 40 fields by NumPy (float32 input is also supported). One native call delivers the 22 independent original streaming route calls through their original ABI, in original order, with unchanged thresholds, formation, input dtype, owner handles, maturity, adaptive updates and state reset. No stream handle, predictions or market rows retained in new native code. Unsupported layout falls back before mutation; after any stateful call failure, raises instead of retrying an already-mutated state.
- Both original WU08 formation and WU08 score flags remain on. In preflight the actual V16 provenance subclass and the existing formation adapter required corrected hook selection; the first successful protected replay also showed that the real V13 input is float64, and safely used its original route fallback. Final candidates incorporate the exact 40-field NumPy conversion and are evaluated separately. New optimization opt-in, separate restart scope flags; rollback simply leaves `TL_FEATURE_PACKET_REUSE=0`. No global replacement of NumPy, no quantization or tolerance-based approval.

## Reproduction

```bash
W=work/lifecycle_population/warm_lifecycle
g++ -O3 -std=c++17 -fno-fast-math -ffp-contract=off -shared -fPIC -I"$(python -c 'import sysconfig;print(sysconfig.get_paths()["include"])')" -I"$(python -c 'import numpy;print(numpy.get_include())')" "$W/feature_packet.cpp" -o "$W/_feature_packet.so"
python "$W/test_feature_packet_reuse.py"
python "$W/test_v16_mask_packet.py"
python "$W/test_v13_route_packet.py"
export TL_STATE_REUSE=1 TL_FORMATION_REUSE=1 TL_COMPILED_REUSE=1 TL_JIT_TIMING=1 TL_V17_SCORE_REUSE=1 TL_COOPERATIVE_SCORE_REUSE=1 TL_REPORT_CODEC_REUSE=0
TL_FEATURE_PACKET_REUSE=1 bash recovery/wu05_run.sh wu09_transport_final
```

`TL_FEATURE_PACKET_VERIFY=1` enables exact direct static and geometry comparison with original formulas, plus original formation verification. Stateful V13 route verification uses independent streams, not re-execution against the same already-mutated state. All nine original frozen folds, multirow original fallbacks and output lifetime tested. 54 actual V16 frozen-domain mask cases + rejection of invalid empty union; 1,680 stateful V13 route packets, 36,960 independent route calls, matured labels delivered to both independent streams, all outputs exact.

The main scope is the fixed 30,000 contiguous real Coinexx August quotes with complete protected runtime. This is computational QC, not trading training, full-population performance, nine-month walk-forward evidence, or live profitability. Fresh process controls are necessary because host timings vary.


## Protected replay performance

| Run | Processing seconds | Complete quotes/sec | Engine tail quotes/sec (125 to 30k) |
|---|---:|---:|---:|
| wu09_control | 55.992 | 535.79 | 793.13 |
| wu09_control_repeat | 56.454 | 531.40 | 779.54 |
| wu09_transport_final | 64.805 | 462.93 | 673.16 |
| wu09_transport_repeat | 64.369 | 466.07 | 665.32 |
| wu09_thread_control | 68.582 | 437.43 | 652.05 |
| wu09_thread_candidate | 73.002 | 410.95 | 592.18 |

Strict two-candidate speed gate vs both fresh controls: False. Candidate gains: {"wu09_transport_final": {"whole_pct": -13.599218531131374, "tail_pct": -15.126182965299684}, "wu09_transport_repeat": {"whole_pct": -13.01317152280732, "tail_pct": -16.11473620916196}}. All completed protected replay comparisons (including direct verification) retain source and lifecycle outputs, 17 native arrays, 267 offers and 41 trades. V13 route packet retained 38,302 independent original calls and avoided 36,561 Python crossings. V16 reused 3,738 original duplicate state-feature builds; all state-specific matrix/inference calls unchanged.

Early BLAS/OMP/MKL pin results (run-specific parity and performance, not generalized approval): {"wu09_thread_control": {"exact_parity": true, "whole_pct_vs_original_control": -18.356926240311022, "tail_pct_vs_original_control": -17.788157234214353}, "wu09_thread_candidate": {"exact_parity": true, "whole_pct_vs_original_control": -23.3000472587887, "tail_pct_vs_original_control": -25.336478423754684}}. Early environment control is executed outside Python, before Numba import. No numerical behavior change accepted without original lifecycle parity.

Paired V13 route fixture gain vs WU08 formation transport: 2007.73 percent; each stream carries independent matured state.

Isolated static callback AB/BA median gains against WU08 (eight active folds plus January): {'12': 38.7, '13': 3.39, '14': 10.07, '16': 51.29} percent; no trading-bot throughput extrapolation.

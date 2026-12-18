# WU11 — Causal scheduler and shared V5 / Local source projection

The WU08 full protected runtime is the control; WU09/WU10 flags remain off. No model fitting, simplified specialist, changed BUY/SELL forecast, rounding, new trade rule or removed downstream lifecycle mechanism. This change is a computational experiment, not permission to weaken inherited infrastructure.

## Implementation

The native scheduler moves the 83 original context slots directly between actual and corrective observer owners, without rebuilding the ambient state for each account on each tick. The native block RAII guard restores ambient context. Actual advance precedes the issued-side handoff, observer advance, and delivery of only originally matured episodes. The original normal mode and shared advance body remain available.

A second native experiment identifies the same matured-source filter, order, raw features and labels in the original adjacent V5 and local specialist calls. The temporary packet contains the union of their existing data projections, constructed once and destroyed after those calls. Independent predictors, callback contracts, sequence scanner, local feature inputs, and adaptive states remain intact. The optional verifier reconstructs both original vectors without executing either stateful callback twice and compares bytes, including Local sequence values. No cross-quote cache or future leakage is introduced by the packet.

Separate diagnostic phase and callback tracing measure the original specialist path; these runs do not qualify speed. The exact protected output comparison covers native arrays, menus, bounded exports, chronological evidence, account paths and trades. See QC_20261218_WU11.json for all observed results and the speed gate. This fixed 30,000-quote August engineering population is not a random or walk-forward performance test.

## Reproduction and guarded defaults

Restore the baseline and preceding archive chain; build `python work/lifecycle_population/warm_lifecycle/build_causal_scheduler.py` and `python work/lifecycle_population/warm_lifecycle/build_causal_prefix.py` (isolated source overlays; conservative floating-point flags). Use `recovery/wu05_run.sh NAME 8 30000` with the WU08 accepted flags:

```bash
export TL_STATE_REUSE=1 TL_FORMATION_REUSE=1 TL_COMPILED_REUSE=1 TL_JIT_TIMING=1 TL_V17_SCORE_REUSE=1 TL_COOPERATIVE_SCORE_REUSE=1
export TL_REPORT_CODEC_REUSE=0 TL_FEATURE_PACKET_REUSE=0 TL_OBSERVER_SCHEDULE=0 TL_POINTER_TRANSPORT=0
```

For control, leave all new switches off. For experimental scheduler, set TL_CAUSAL_ENGINE=1 TL_CAUSAL_RESIDENT=1. For shared projection, additionally set TL_CAUSAL_V5_PACKET=1. Set TL_CAUSAL_V5_VERIFY=1 and TL_CAUSAL_TRACE=1 only for diagnostic verification; TL_CAUSAL_CALLBACK_TRACE=1 additionally enables diagnostic callback timing. Disable tracing and direct verification for speed runs. Runtime switches participate in restart scope.

The principal measured bottleneck is actual-account specialist work, not observer context switching. Further speed research should first target source-identified repeated local economic, V18 and V21 work and keep state/update authority independent. Full-runtime reproducible speed gains and exact output parity, rather than isolated component gains, govern promotion.

## Result / approval

Both candidates pass exact protected replay parity; 759/759 direct source packets match the independent originals. The packet avoids 181,823 duplicate probe inspections and shares 176,577 eligible historical rows. On uninstrumented replay the original control is 482.49 quotes/s overall and 774.06 quotes/s after quote 125. Resident-only is 494.60 overall and 761.85 after quote 125. Resident + packet is 492.89 overall and 756.92 after quote 125. Neither passes the tail-speed gate on this control, so no repeat speed qualification or default promotion is justified. All WU11 switches remain off by default. Control and candidates each emit 267 offers and 41 settled trades. These are engineering results only; they do not establish full nine-month or live performance.

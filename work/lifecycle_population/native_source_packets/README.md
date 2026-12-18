# Native source-specialist packets — R5A / R5B / V4 / V7

Our mission remains the full inherited Triple Ledger system, improved through additive, highly advanced cooperative adaptive intelligence, with genuine walk-forward survivability as the objective.

Parent checkpoint `09bb843aaf8b5eae533bd121acb0f1055a90af24`, allocated native V19/V20 packets on the established complete inherited runtime. Canonical reference remains unchanged. The new candidate is a separate launcher and module; no original specialist, authority, model, rolling book or lifecycle file is rewritten.

## Profile-driven scope

`profile_selected.json` and `profile_native.json` come from the restored allocated parent on a 30,000-quote January engineering replay, using Python profiling after the first received block and native samples, without source tracing. V7's full `calculate` had 723 calls / 1.125 s cumulative; R5 `calculate` 1,446 / 0.978 s; V4 `calculate` 723 / 0.569 s. Other measured candidates include V18 received stages, V6 and R5CDE; timings include profiling overhead and are not wall-time estimates for full populations.

## Exact computational packets

- **R5A/R5B**: native original 101/180 per-side basis, all eight existing frozen heads per variant, all six original mode expressions per side, original selected-mode decision and output fields (224/383). Same numeric operations including NumPy expm1/log1p/arcsinh and exact rank/dtype matrix products, causal ordered quote paths with the original predecessor lags (no future data). Shared side-independent transforms only inside the current call, no market-row cache. Validate original coefficient names once instead of once per side per prediction. Bounded integer range and unsupported layout fallback to the parent. R5CDE remains original and connected, receiving the exact R5B output.
- **V4**: exact 131 input fields, frozen 17 folded probability models, 21 original score pairs, direction decisions, all five competing diagnostics, all original per-score thresholds and original ordinal control, all 329 result fields. Retain original NumPy matrix product for local scores and frozen weights, and original exp ufunc. `use_pipeline=True` and unsupported inputs use original path.
- **V7**: 278-field input assembly, narrow/broad specialist predictions, all 14+14 specialist output fields, four prototype IDs and weights (314 total). Native orchestration, gather, score reductions, assembly. The original scaler/basis and Ridge prediction calls, original distance/argpartition/weight routine, and existing independent resident LightGBM groups are retained as exact numerical kernels. Initial native scaler rewrite did not reproduce original floating-point bytes and was removed; no tolerance relaxation. The actual bound owner maintains its established independent BUY/SELL heads and same frozen banks. No additional feature history, no new model fits.

Original source pins and owner-held arrays are enforced. Numerical compilation uses no fast-math or floating-point contraction. Original downstream paths are unchanged, including loss ledger entry authority disabled by existing engineering config, original trade lifecycle, fixed 0.01 lots, one position, 120-second book, and no future quote access. Existing original fit flags remain; this work does not train new models. Python callbacks and exact NumPy/model kernels remain where needed; entirely native *orchestration* does not mean deleting these numerical mechanisms.

## Reproduce

From `work/lifecycle_population` in the pinned environment with the original tape and frozen assets restored:

```bash
python native_source_packets/build.py
TL_PROFILE_PARENT=native_packets TL_DISPATCH_STAGE=deep TL_PY_PROFILE=1 bash native_hotpath/profile.sh january "$PWD/native_source_packets/profile30k" --prefix 30000
TL_SOURCE_PACKET_PARITY=1 TL_SOURCE_TRACE=1 bash native_source_packets/launch.sh january "$PWD/native_source_packets/parity30k" --prefix 30000
bash native_packets/launch.sh january "$PWD/native_source_packets/parent60k" --prefix 60000
bash native_source_packets/launch.sh january "$PWD/native_source_packets/all60k" --prefix 60000
bash native_source_packets/launch.sh january "$PWD/native_source_packets/all60k_repeat" --prefix 60000
bash native_packets/launch.sh january "$PWD/native_source_packets/parent60k_repeat" --prefix 60000
python native_source_packets/test_edges.py
python native_source_packets/qualify.py
```

Use new output directories, or inspect the included receipts. Each benchmark is chronological and serial, A/B/B/A with no trace or duplicate prediction. Timing includes initialization. `TL_SOURCE_PACKET_STAGE=r5`, `v4`, `v7` isolates individual components; default `all`. Original parent launcher is the rollback. Protected-month and actual forward MT5 use are not authorized by this engineering candidate.

## Engineering disposition (2026-12-18 CT)

- Combined 30k trace matches all 85,666 inherited callback digests and all settled trade bytes, with 3,104 individual source packets compared directly byte-for-byte (R5A/B 1,552, V4 776, V7 776). R5 12,416 head evaluations; V7 and V4 retain their original independent models.
- Two matched uninstrumented 60,000-quote pairs: +6.60% and +11.23%, pooled 1228 to 1339 quotes/s (+9.05%). Post-first-block, 1770 to 1906 (+7.71%). Each run: 286 opportunities, 110 closed trades, $99,982.84 ending balance, identical trade records and stable receipts. Each candidate run eliminates 68,276 successful packing calls, 23,634 stack fallback calls and 11,817 native clip calls; native model bank/head counts and other established model dispatch counts identical. No full-population performance conclusion.
- Additional boundary fixtures: 85 native packet comparisons, 24 R5 exact raw source formula byte comparisons, 22 future-only quote mutation checks, all nine V7 parent-side combinations, and four deliberate original layout/pipeline fallbacks. The separately rejected native scaler prototype and signed-zero/initial V4 persistent-term mistakes were corrected or rolled back before combined qualification.
- Preferred for next **engineering** qualification: all three source packets. The older parent remains available and production/native MT5 deployment is not qualified. Next profile this new runner with no trace and prioritize V18 received stage, V6 source and R5CDE; retain all its independent models and causal ordering.

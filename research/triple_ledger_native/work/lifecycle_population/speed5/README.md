# H06R4B exact native policy projection — candidate only
The original H06R4B per-event adapter repeatedly builds identical arrays
to evaluate each threshold, role, and memory variant. This candidate
computes the same three eligible actions per mode exactly once, with
original early-harvest, survive, runner, recover, joint, shadow-gate and
adaptive-memory arithmetic. Both cost and reanchor modes remain active
where the original model supplies them. Every original or shadow gate is
preserved; no change in authority or coefficients, horizons, or data access.
Unsupported input returns to the unchanged source implementation.
The original multi-event policy and its training routines are not replaced.

Build and test:
```bash
bash work/lifecycle_population/speed5/build.sh
python work/lifecycle_population/speed5/test_exact.py
```
The pure differential kernel comparison uses the original source AST,
the original observed-grid native library and frozen model banks for
Feb–Sep, plus stressed boundaries and memory cases. This is not trading
performance grading. 2,241 cases, 320 real causal event rows, 134,460
exact role-output values, ~8.5x faster kernel in this run. The candidate
is **not whole-engine-qualified**. Same-engine end-to-end settlement
and state comparisons remain required. Do not make this the default.
Only use the optional engineering flag after restoring the qualified
runtime and building the prior extensions:
```bash
TL_EXACT_SPEED=4 TL_HAZARD_EXACT=1 TL_HAZARD_PARITY=1 \
  work/lifecycle_population/run_coinexx_protected_month.sh \
  --month 8 --engineering-prefix 33793 --out /path/to/new-engineering-output
```
No claim that this flag accelerates the complete bot by 8.5x.

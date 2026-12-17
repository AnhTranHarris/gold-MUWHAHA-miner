# V5 incremental frozen authority — speed6 (experimental)
 
Preserve the original inherited Triple Ledger and downstream mechanisms. V5 previously rebuilt the full 19-expert probability surface, regime groups, and both frozen feature matrices on every authority callback, even though the cooperation output is only the current 492-field row. Speed6 reuses byte-identical historical inputs, handles a speculative last query separately, and calls the existing original adaptive online machinery with **all** expert rows, times, label maturity and regime groups. Prefix changes/truncation cause exact rebuilding; no lookback limits or future data are introduced.

- Default candidate mode reuses full feature matrices but calls the original frozen predictors with the full original matrix shapes. No changes to weights, features, authority or thresholds.
- Optional `TL_V5_TAIL_EXPERIMENT=1` retains the original model and uses only the current output calculation with a shape-compatible trailing 4–7-row BLAS call (all 1–7 rows for smaller prefixes). It does **not** remove historical expert inputs from the online algorithm. This is deployment-specific and not yet qualified. It avoids allocating the historical frozen feature matrices. Never enable it implicitly.
- Prefix comparison uses native bytewise memcmp where available (NumPy fallback). No hash collision or blind stale prefix reuse. 
- Candidate launcher SHA-pins both original runner files, registers its own files and experimental flags in the restart contract, and leaves the existing baseline launchers intact.
 
## Reproduction and use
With pinned model artifacts and original native runner dependencies already installed:
 
```sh
OPENBLAS_NUM_THREADS=1 python work/lifecycle_population/speed6/benchmark.py work/runtime/triple_ledger_cumulative/original_v5
# Engineering only, make paired native settlement journal checks first:
TL_SPEED6_PARITY=1 bash work/lifecycle_population/speed6/launch.sh january /new/output --prefix 12000
TL_SPEED6_PARITY=1 TL_V5_TAIL_EXPERIMENT=1 bash work/lifecycle_population/speed6/launch.sh january /new/tail-output --prefix 12000
```
 
`benchmark_final.json`: original fitted model banks, generated engineering stress inputs (not actual Coinexx quote trades). Both variants matched 111 complete 492-field authority packets independently, including prefix changes, repeated speculative queries, and rollback; additionally every full historical expert/group array and frozen latest probability were compared at each of 240 growing-prefix queries per variant. At 100,000 historical rows the isolated static path measured 6.33x (full shape) and 44.36x (tail). Results are platform-specific. The new launcher syntax and SHA-pinned integration compile, but no entire native engine or settlement journal comparison was run in this host session. Do not claim trade performance, whole-engine speed, or cross-month native handoff on this evidence.
 
## Sustained execution constraint
The host reset is an infrastructure failure and cannot be fixed by arithmetic optimization alone. Use a durable external execution host with original tapes and native state kept live across work chunks. Persist only trade settlements, compact progress/checkpoint receipts and small source deltas, never a second copy of original Coinexx tapes. A journal is not a serialized native heap; cross-process restart still requires original chronological replay until full native state serialization is implemented. The baseline runner and its earlier checkpoint witness remain unchanged. New candidate runs require their own restart scope.

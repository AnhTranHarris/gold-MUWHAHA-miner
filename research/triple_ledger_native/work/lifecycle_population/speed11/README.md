# Speed11 candidate: resident frozen LightGBM prediction groups

Parent Speed10 commit `4639c9fbe2780cdce14a90dc6da9ec49d7b321ab`.
Additive launcher only. Frozen R1, R2, R3, V5, V7 narrow and broad BUY/SELL head groups
use the original LightGBM single-row FastConfig API in native head order. No tree
threshold, model weights, training, directional logic, causal clocks or exit
policy changed. Whole stage packets and original model calls remain available
for exact comparison; unsupported shapes use original interface. Each group
holds its own immutable predictor instances. Any handle/iteration identity
change permanently disables the native group. The bounded 128-entry per-group
memo shares only exact repeated input bytes and corresponding original frozen
predictions, separated by dtype and model group. No live-adaptive statistics,
labels, shadow-teacher or realized cash state use this memo. Output is copied
so consumers cannot mutate cached entries. Use this only for pinned frozen
inference call sites; it is not a generic memo for mutable model fitting.

## Reproduction
Use pinned full parent workspace and data, standard Python (assertions enabled).
The companion Drive package includes the restored acceleration source/binaries,
not raw tapes or model assets. `restore_check.py` verifies source pins, dependency
versions and January tape; no new quote data is generated.
```bash
python work/lifecycle_population/speed11/restore_check.py
bash work/lifecycle_population/speed11/build.sh
python work/lifecycle_population/speed11/test_groups.py
TL_V5_TAIL_EXPERIMENT=1 TL_SPEED11_GROUP_PARITY=1 \
 bash work/lifecycle_population/speed11/launch.sh january /absolute/new/parity --prefix 30000
python work/lifecycle_population/speed11/bench.py
```
Use fresh QC output paths. Group-only candidate had exact parity but no throughput
gain; it is not promoted. The 30,000 quote prefix is an engineering test, not a
nine-month evaluation. Full native state checkpoint/continuation is not
implemented. Preserve chronological in-process execution and original adaptive
mechanisms. Do not apply independent month parallelism to dependent learned
state. Retain Speed10 for rollback.

## Measured disposition
Two sequential order-reversed timing pairs: Speed10 mean 1363.43 warm quotes/s; Speed11 exact reuse candidate mean 1368.86 (+0.398%). This difference is not a meaningful acceleration; do not promote. All seven run journals and all non-timing receipt fields matched exactly. 23396 head comparisons and 5655 affected complete-packet comparisons passed; 11846 redundant head evaluations avoided in the instrumented run, without an end-to-end gain. See qualification.json.

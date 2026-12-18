# Speed12: exact cooperative packet graph and native side geometry

Parent: Speed10 commit `4639c9fbe2780cdce14a90dc6da9ec49d7b321ab`.
This is a separate engineering candidate, not a new trading strategy or a
replacement of inherited intelligence. Source hashes pin the known implementation.

* C++ wrappers reuse a complete frozen specialist packet only for identical
  input bytes/scalars on the same pinned owner. The original callable is still
  authoritative on every miss. Maximum 128 entries per node; no state or model
  transfer across processes. The refined candidate binds only the nine
  productive packet nodes demonstrated in the initial run. An explicit
  TL_SPEED12_ALL_PACKETS=1 option preserves the initial wider experiment;
  it is not the refined configuration.
* V13/V14/V15 separate BUY and SELL geometries retain the exact feature
  positions, mask, interactions and signs. Native float32 packing retains
  NumPy tanh and ordinary original fitted model operations. Unsupported
  shapes use the original. V16/R99 state-feature packing retains seven states
  and three family masks, including negative zero. No -ffast-math or FMA
  contraction. All policies, causal histories, teachers, matured learning,
  hold and exit stages continue unchanged.
* Parity mode calls the original frozen packet on each hit and compares bytes;
  side geometry and state-feature calls are independently byte-compared.
  Any mismatch fails; no tolerance or substitution. These are engineering
  parity tests, not profitability training or evidence of live survivability.
* Runtime remains January engineering qualification only. Existing state is
  in process; full serialization of the complete adaptive state is not
  implemented. The recovery archive restores the acceleration files over
  existing source/model/tape assets, never regenerates quote tapes.

## Reproduce on the pinned workspace
```bash
bash work/lifecycle_population/speed12/build.sh
python work/lifecycle_population/speed12/test_graph.py
TL_V5_TAIL_EXPERIMENT=1 TL_SPEED12_GRAPH_PARITY=1 \
  bash work/lifecycle_population/speed12/launch.sh january /absolute/new/parity --prefix 30000
TL_V5_TAIL_EXPERIMENT=1 \
  bash work/lifecycle_population/speed12/launch.sh january /absolute/new/refined --prefix 30000
```
Use fresh output directories. See `qualification.json` for measured outcomes
and selection. Never infer full-population or MT5 demo performance from this prefix.

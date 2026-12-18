# Direct native source policy routes: V9–V11

Parent: 239f154206908fd7b3de291f0254d23505a9a4fd. The preceding candidate
incrementally packed V9–V11 source-policy matrices. Inspection established that
V9, V10, and V11 already had some persistent policy state; the expensive
remaining work was prefix comparison, conversion and packing at the Python
boundary, and a complete two-stream event union replay. This candidate removes
those redundant operations for the **trusted native projection producer**.

- V9 uses the original Numba route/allocate loop and exact prediction/EMA
  arithmetic, consuming strided structured columns directly. The prior
  immutable-prefix snapshot is redundant under the producer's contract.
- V10's 15 route kernels per source mode (plus original two direct choices)
  and V11's two admission and two adaptive kernels per mode (plus five direct
  choices) read the immutable packed C++ row/parent/static arrays directly.
  Each adaptive kernel retains only unresolved selected-row ordinals and its
  original decayed feedback state. The original maturity, scheduling,
  thresholds, directional correction and capacity logic are retained.
- All seven V11 native/event union variants per source mode retain their
  original slot admission and pressure state. They process strict-prior
  fill ordinals, merge ties native first, and use private scratch state for
  the current fill and any provisional decision. The prior one-quote clock
  reversal may retain an already committed, still-present observed fill.
- Cold-start bundle 1 behavior is preserved exactly; later-bundle policies
  are evaluated separately using the stored original frozen model tables.
- Existing V10 density specialization remains intact.

This optimization does not replace any mechanism, re-fit a model, change any
trade risk setting, extend the 120-second operational ledgers, or add another
raw tick dataset. Derived source projections and V9's internal original
decision arrays can still grow by source bundle; V10/V11 pending selections
are no longer full decision histories. The direct interface is not a general
historical-matrix API: do not use it with mutable or reordered committed
input. Original methods remain available for arbitrary-input evaluation and
engineering parity. The protected later-month account runner is still not
qualified for execution. The later-bundle tests are frozen source input
fixtures, not actual February–September market replay.

## Reproduce from the recovered project

From `work/lifecycle_population`:

```sh
python policy_routes/build.py
python policy_routes/test_fixtures.py
python policy_routes/test_reversal.py
python policy_routes/test_abi.py
python policy_routes/bench_union.py
TL_ROUTE_PARITY=1 TL_SOURCE_TRACE=1 bash policy_routes/launch.sh january /absolute/new/qc30k --prefix 30000
bash policy_projection/launch.sh january /absolute/new/parent100k --prefix 100000
bash policy_routes/launch.sh january /absolute/new/candidate100k --prefix 100000
```

The expanded-fixture benchmark initially exposed NumPy structured-array concatenation dropping 4 bytes of native row padding. The benchmark now preserves the 112-byte layout, and the direct interface explicitly rejects incompatible layouts.

Use the canonical Coinexx real-tick files and existing frozen artifact pins.
No original source or existing checkpoint is overwritten. See qualification.json.

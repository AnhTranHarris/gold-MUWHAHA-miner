# Triple Ledger: Historical Independence / finite V9–V11 source policy candidate

**Status: experimental, component-qualified, NOT promoted.** Inherits `carson/triple-ledger-shared-evidence-plane` at `16fe8674b11d9c33d709a461e562bc3e85584b39`. No modification of parent, production branch, original model coefficients, execution owner, governor, ledger or trade expiry.

## Why
The inherited V9/R32–R35, V10/R36–R44 and V11/R45–R49 stage routing preserved valuable two-mode directional, trajectory, survival, capacity, admission, competitive-reservation and corrective intelligence. Their received-prefix implementation nevertheless retained three month-long policy input copies. A decision at quote j−1 after prefill at j could trigger three independent complete historical reconstructions. V11 event union also retained an archive-compatible full-prefix route. Those are research transport dependencies, not an intrinsic requirement of the direction and trajectory equations.

There is a separate, important semantic issue: original R35 and other adaptive routes deliberately use 1,800,000 and 7,200,000 ms decay constants, and V9 relative scores use 30 and 120 second exponential recurrences. Truncation changes these online corrections. The candidate intentionally requires a 120-second source-feedback window, including the source decision timestamp; it never declares equivalence to the full-prefix decision stream. Frozen learned weights and analog/grammar/context heads are unchanged. The original specialist remains the protected control; no generalization to one shared trading policy.

## Implementation
- `window.hpp`: one monotonic cursor across V9/V10/V11, preserving exact quote ordinals, unique fill identity, inclusive 120,000 ms cutoff, and one received-quote slack for prefill/decision ordering. Older rewinds fail closed. No historical prefix reconstruction.
- `install.py`: replaces those three input producers with the bounded window, shared reusable native row scratch and original static inference. Removes three earlier-prefix handlers, redundant monthly prefix buffers, and the V11 full-history union compatibility function (native delta callback required). Labels remain visible only after inherited witness and 32-second maturity conditions. Research-reporting probe storage remains in the parent; this candidate does not remove that archive or claim other mechanisms cannot read it.
- `catalog.hpp`: V9–V11 current decision must have an explicitly authorized causally available model bundle. No calendar-month fallback in these three policy inputs. Archived model ID still selects frozen coefficient tables. A model cannot become available before its catalog time. Actual session, volatility and price geometry still matter.
- `generate_routes.py`: pinned extraction of the already inherited native V9–V11 scoring/route functions. Uses bounded, scratch-only route transactions; all touched cells, slots and selected vectors restored after each preview. No retained old trade-derived online corrections in these selected policies. Model threshold tables remain frozen. Transient work is bounded by event density, not research duration. Reuses a single score packet across nine V9 policies. This is finite-window evaluation, NOT a claim that all within-window calculations have become constant-time.
- `finite_bridge.py`, `run.py`: fail-closed native binding of unchanged calibration tables after the inherited graph installs callbacks. V11 union remains the original native streaming algorithm, including its compact pressure state. Other stage-specific model states (V6–V8, V12–V21, etc.) are NOT redesigned by this delta.
- `build.py`: build into a fresh private stage from the verified parent's private stage. SHA checks protect exact generated source and route equations.

## Reproduce
Assemble inherited generator folders as siblings as required by the parent build, including native_source_graph and shared_source_plane. The historical-independence scripts expect that same assembled lineage root.

```bash
python "$LINEAGE/shared_evidence_plane/build_candidate.py" "$RUNTIME" "$PARENT_STAGE" --lineage "$LINEAGE"
python build.py "$PARENT_STAGE" "$CANDIDATE_STAGE" "$LINEAGE"
g++ -O2 -std=c++17 test_window.cpp -o test_window && ./test_window
g++ -O2 -std=c++17 test_population.cpp -o test_population
./test_population "$RUNTIME/../tl_range05_scratch/raw"
g++ -O2 -std=c++17 -I"$PARENT_STAGE" test_catalog.cpp -o test_catalog && ./test_catalog
python generate_routes.py "$LINEAGE" finite_routes.cpp
g++ -O3 -std=c++17 -ffp-contract=off -fPIC -shared -DTL_WINDOW_TEST finite_routes.cpp -o finite_test.so
OPENBLAS_NUM_THREADS=1 python test_routes.py "$RUNTIME"
g++ -O3 -std=c++17 -fPIC -shared "$LINEAGE/event_policy_plane/union.cpp" -o union.so
python test_union.py "$RUNTIME" "$PWD/union.so" "$LINEAGE/event_policy_plane/test_union.py"
TL_EVIDENCE_LINEAGE="$LINEAGE" TL_HISTORICAL_STAGE="$CANDIDATE_STAGE" TL_INHERITED_RUNTIME="$RUNTIME" TL_R03_GOVERNOR=1 TL_GEOMETRY_CAP=1 TL_EVENT_UNION_NATIVE=1 python run.py --offset 5015135 --n 90000 --chunk 317 --tag historical90k
```

For policy timing vs the parent commit/preview implementations (independent of live execution):

```bash
g++ -O3 -std=c++17 -ffp-contract=off -fPIC -shared "$LINEAGE/native_source_graph/graph.cpp" -o parent_graph.so
g++ -O3 -std=c++17 -ffp-contract=off -fPIC -shared "$LINEAGE/shared_source_plane/routes.cpp" -o parent_routes.so
OPENBLAS_NUM_THREADS=1 python benchmark_parent.py "$RUNTIME"
```

The last full-owner command requires full assembled runtime libraries and original Python dependencies, beyond compiled source binary. Do not copy a candidate binary over the protected original. The native test-only arbitrary-prefix exports are not compiled into the candidate shared library.

## Qualification boundaries
- View test covers 90,000 quotes in each of nine actual Coinexx months from offset 5,015,135. It checks both received and preceding decision views, not execution or settlements. Full-prefix row count is a transport-work comparison, not native CPU time or throughput.
- Policy test checks 648 actual archived January probe rows with 8 frozen fitted model IDs (2–9). V9 uses archived frozen weights and original independent Python formulas, V10 consumes archived static packets from V11 capture and original C++ router, V11 uses unchanged archived numeric heads and original C++ admission. This is a controlled packet qualification, NOT eight out-of-sample market simulations. Shift test fixes model ID and relative timestamps; no claim of full EA date-invariance.
- Original full-prefix vs candidate finite-window decision changes are an explicit promotion blocker until complete directional/trade lifecycle grading. This is not a trading improvement receipt. No training occurred.
- Historical conditionality outside this scope remains (R4/V5 row-count packet retention, V6–V8 adaptive state and fallback/reference routes, V12–V21 long-lived online state, PLERCI and HFT). Audit their precise authorized state vs raw records; do not delete specialized intelligence. Teacher embargoes remain separate from 120-second actual economic ledgers. Market geometry must remain at most 3600 seconds across all paths.
- Native source output, fills, settlement, costs, account, exact quote chronology, six independent side-ledger lanes, 24 reciprocal paths, and 5/15/30-second grades must all be compared on full chronological data. Run held-out walk-forward only after lineage training lock is lifted by authorization. No claim of 30k end-to-end quotes/s.

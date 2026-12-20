# Triple Ledger native interconnected source graph — 2026-12-19
Predecessor: `carson/triple-ledger-native-trailing`, commit
`4030c9b5bcee62295466d4a1a2f1c9bc4f589973`. Research candidate, not a
replacement approved trading engine. No WU-series dependency, no fitting or
directional/profit training.

- V9 economic distribution static inference plus nine independently functioning
  allocation routes per schedule use a native received-prefix cache, with an
  undo transaction for the current unfilled row. At the next source event,
  finalized rows are committed using their actual received fill timestamp.
  The original parent prefix is still assembled by the original engine; it is
  not yet a fully native single-pass source transport.
- V17 separate phase/structural and regime geometry, frozen BUY and SELL
  heads, 17 policies per schedule, seven reservation states and original
  branch horizon. The branch teacher evaluates only the requested row's
  reservation snapshot and subsequent 90-second branch, not the full prior
  research population for every target.
- V18 separate directional morphology neural heads, all five score contrasts,
  two independent cohort lanes per schedule, five probe contrasts and six
  composition policies. The original native cohort/probe functions are
  linked directly. V19 separate origin/stage pairs and gates; V20 original
  risk/latency/distribution heads; V21 both mixture banks, each forest,
  distinct renewal distributions and target contrasts.
- Preserve original thresholds including the effective legacy strided-pointer
  ABI for V17/V18 native slot admission; logical correction decisions use the
  actual logical thresholds. That discrepancy is intentionally not recalibrated.
  Changing it would be a behavioral redesign, not a speed-only migration.
- R61/R99 packet path and native paired downstream recipient are retained.
  All input quotes are received chronologically; no archived offer schedule.
  Operational source inputs are causal. The original delayed research targets
  are not consulted before maturity. Distinct downstream accounts retain
  independent decisions.
- Source graph library consumers use direct C ABI function pointers; Python
  remains the harness, earlier source callbacks and source-to-recipient
  orchestration. This is not yet a single native executable or MQL5 EA.
- Remaining V10/V11 and earlier source assembly still reconstruct prefix
  histories; existing source diagnostics and V18 inherited long-decay state
  need bounded-runtime redesign before production approval. A 120-second
  operational history constraint is not certified by these bounded tests.
  V17 teacher research branch horizon is not a live trading ledger.
- Model archive pins identify all coefficients, thresholds, frozen networks
  and original distributions used. No duplicate tick dataset or binary model
  bank in GitHub. Rebuild from the existing protected runtime.

## Reproduce
From the native recovery project root, restore the preceding branch's
dependencies and original runtime, including the original V18 memory module.
```bash
cd native_source_graph
export TL_INHERITED_RUNTIME=/absolute/path/to/triple_ledger_cumulative
./build.sh "$TL_INHERITED_RUNTIME"
export PYTHONPATH="$TL_INHERITED_RUNTIME"
python run_graph.py --check --tag ref8k --n 8000
python run_graph.py --tag native8k --n 8000
python run_graph.py --tag native30k --n 30000
```
Reference mode explicitly performs both original and candidate inference, so
only non-check runs count as performance measurements. Use the same numeric
offset/quote count and scope before comparing throughput. Wall time includes
callback initialization, original quote advance, and paired consumer finish.
Native advance time excludes Python setup but includes any remaining JIT and
source/recipient work during advance. Do not extrapolate from partial tests as
if the full nine-month run or demo trading were validated.

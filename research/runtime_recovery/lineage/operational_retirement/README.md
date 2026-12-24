# Operational retirement — 2026-12-23

Parent: Git commit 84005c4e64cfd8b0f84963c89f69bc55d7083a34; exact parent bundle SHA-256 48694eded500f4f44ef9faf75ca5ae8cfeb5b3269ceb8f735f8e44ee9115cf53. Protected inherited model and data pins remain immutable.

## Lineage and contracts

* Absolute source identity is issued once, never reused. Source anchors retain their exact fill/side mapping for 120,000 ms; sparse discontinuities preserve exact chronological gap epochs. No full-prefix reconstruction. Tape remains read-only external input.
* Native actual and observer execution share a single pending identity schedule. They keep distinct directional/economic policies and independent outcomes. HFT/PLERCI shadow payload is retained only while its genuine maturity or settlement obligation remains. No unconditional independent duplicate schedule.
* The Actual, Maximum Profit, and Maximum Loss authorities remain separate; the 120,000-ms fill-age limit is enforced against causal market time. Retired evidence cannot be retrieved. A genuinely unresolved actual settlement retains only the indispensable actual identity/payload, not counterfactual history. It is deleted immediately after settlement.
* Operational mode is explicitly enabled via `--operational-replay` and implies lean mode. No retired ledger spool, source decision NPY, projection NPZ, order history, lifecycle, HFT, prediction, protection, or trailing archives. Current source schedule, current joint observer, sparse live order projection, aggregate counters and fixed summaries remain. These outputs are engineering aggregate receipts, not a new trade recordkeeper.
* `--operational-witness` adds bounded stream digests and byte counts for comparison against the separately run full-materialization reference. SHA-256 for source floating-point stream; FNV-1a for native binary streams (not cryptographic). No history used by inference. Normal operational mode omits witnesses too.
* Full research archives are still available only via the separate existing replay mode; they are not required for operational replay. The separate QC path retains archived behavior to support regression verification. MT5 broker history is the intended ultimate historical recordkeeper, but MT5 EA conversion and qualification are not yet performed.
* No new trained model, policy simplification, discretionary reset or opportunity sampling was introduced. Finite ledgers, one-hour market inputs, and existing causal model authorization retain their established purposes. Remaining compact multi-timeframe summaries and adaptive specialist state are not trade archives.

## Reproduction

Use Python 3.12 with the bundle-pinned dependencies and original protected runtime/tape. Start with a fresh work directory.

```bash
python restore_and_run.py --runtime /path/to/triple_ledger_cumulative --work /fresh/op --offset 5015135 --n 450000 --chunk 317 --tag op450 --operational-replay --operational-witness
g++ -std=c++17 -O3 lineage/operational_retirement/witness_hash.cpp -o witness_hash
python lineage/operational_retirement/grade_operational.py /fresh/reference direct450 /fresh/op op450 --hasher "$PWD/witness_hash" --out grade.json
```

Reference uses the same received quotes and chunk with `--lean-replay` rather than operational mode. Rebuild source using `lineage/bounded_memory/build.sh` in a fresh stage; downstream build includes `lineage/operational_retirement/install_pair.py`. Unit tests use the generated dual and max-loss header locations. See the receipt and logs for actual measured gates. Diagnostic and production-like paths must not be mixed. This is a research checkpoint, not a live deployment or profit guarantee.

## Promotion criteria

Exact execution/economic regression, causal delivery and strict expiration, no historical row output, 30,000 QPS and sustained RSS plateau, full multi-regime walk-forward survivability, MT5 parity. Measured performance and qualification status are reported independently; a slower but structurally bounded checkpoint is not promoted. Long September test has no new settlements after the first 450k quotes; it establishes neither profitability nor multi-regime survival.

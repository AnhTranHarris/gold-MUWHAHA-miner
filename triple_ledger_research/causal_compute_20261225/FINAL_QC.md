# Triple Ledger — causal compute redesign, 2026-12-25

Status: **research_unpromoted_regression_gate**
Selected research variant: resident. Protected checkpoint: 23,845 QPS, commit 30b8354ee9a53bb385b023925f5d789052146e22.
Promotion threshold in this environment: 28,148.52 QPS on both sustained repetitions. Target: 300,000 QPS.

## Sustained exact full-engine replay

| Variant | QPS | Exact | Memory plateau | Peak ledger quotes |
|---|---:|---|---|---:|
| edge1800 | 28,148.52 | Control | True | 1162 |
| joint1800 | 24,514.33 | True | True | 1162 |
| geo1800a | 24,110.19 | True | True | 1162 |
| wide1800a | 25,075.24 | True | True | 1162 |
| resident1800a | 28,369.64 | True | True | 1162 |
| residentwide1800a | 27,578.10 | True | True | 1162 |
| resident1800b | 26,845.74 | True | True | 1162 |

## 450,000-quote isolation tests

| Variant | QPS | Exact |
|---|---:|---|
| edge450 | 21,406.68 | Control |
| geo450 | 23,404.51 | True |
| sensor450 | 20,877.52 | True |
| combined450 | 22,540.79 | True |
| wide450 | 22,823.18 | True |
| resident450 | 22,369.92 | True |

## Mandatory gates

- repeat_speed_exceeds_historical_peak_and_controls: FAIL
- all_operational_and_witnesses: PASS
- training_packet_exact: PASS
- post_warmup_memory_plateau: PASS
- ledger_cap: PASS
- geometry_differential: PASS
- weights_unchanged: PASS
- resident_differential: PASS

Training-stream identical: True; events: 91519.

## Engineering decisions

- Market geometry: one rolling extrema dominance chain per independent bid/ask max/min; only three recent frontier descriptors. Copy only time-expiring endpoints that a delayed authority may still request. Preserve the inherited frozen feature arithmetic and long-timeframe market state.
- Shared sampling: the occupancy directory reduced repeated lookups and matched 25,750,368 exact fields, but caused sustained computational overhead in isolation. Excluded.
- Cooperative tree inference: 382 trees and 10,420 nodes; 2,530,818 bit-exact comparisons. All three alternative inference kernels were slower. Excluded.
- Late graph: a bounded active origin pool preserves independent V19/V20/V21 state, and dimension-specific exact SIMD kernels maintain scalar addition order. No learned coefficients changed.
- Circular market-state store: reusable power-of-two storage clears old entries rather than continuously alloc/free segmented blocks; growth is to concurrent market-state high water, not total replay rows.
- All comparisons use identical September tape bytes, identical offset, full inherited pretraining graph, and unmodified execution/training binaries. Optional diagnostics are restricted to separate research runs.

## Limitations

- Exact replay and training continuity on September interval, not evidence of profitability or complete walk-forward validation.
- 120-second, 1200-quote trading ledgers remain unchanged; one-hour market geometry and four-hour bounded aggregates are separate inherited market evidence; no guarantee all inherited nonledger states meet a universal 120 s limit.
- Sensor and forest variants intentionally not included; separate rejected experiments.
- Isolated kernels and 450k runs are not sustained QPS acceptance.
- R03 stress uses research-only $950 and does not change normal fixed-lot control.

The full inherited Triple Ledger must remain the trading engine. Preserve intelligence, challenge implementation, eliminate waste. A faster isolated component or one peak QPS observation is not the acceptance criterion.
PASS: bundle hashes, inherited inputs, Python versions, native library linkage


Archives (Google Drive):
- Research: https://drive.google.com/file/d/10AooEWtwI4y6JcwmiU15gjtfg6J1HIKh/view SHA-256 54920663f2617a9ea144b598d0143dc189219db6e1d987e3226de4e77e93e571
- QC: https://drive.google.com/file/d/1D_RCqsyqZTx7GwpGS7qP3DQdYzQkT7lf/view SHA-256 c1a211f30b93eb9371344b448f98b471e4b8e8cee4ca1621a4682093457ef880

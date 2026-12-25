# Triple Ledger — cooperative native paired transition owner

Status: **research_unpromoted_regression_gate**. No live promotion. Parent 28,369.64 QPS historical peak; protected checkpoint 23,845 QPS remains untouched.

## Structural changes

- One received quote transition per lane owns both independent Profit and Loss domains. Shared immutable anchor, market clock, signed cash and path transition preparation; separate directional extrema, persistence, executable-latency and economic authorities.
- Demand-only six-field 120s direction projection in place of unused complete 680-field view copies; full 17-window Profit and Loss views remain available at authorized demand.
- One reverse sweep for all six short-clock sensing features, with independent BUY/SELL topology heads sharing sampled market coordinates, area, spread and time. Reuse the canonical sensing clock packet.
- Nonretaining operational ledger retirement increments the count without constructing a disallowed historical report record. The existing archive-retaining reference path remains available separately.
- Rejected dynamic and latched flat-account paths: output continuity passed, but short throughput was lower. The latched variant avoided 355,348 empty trailing maturities; no idle fast path was carried into the selected candidate.

## End-to-end measurements

| Replay | Quotes | QPS | Exact comparisons |
|---|---:|---:|---|
| resident450 | 450,000 | 22,369.92 | Reference |
| pairdomain450 | 450,000 | 23,264.62 | 57 + 14 matched |
| pairidle450 | 450,000 | 21,689.37 | 57 + 14 matched |
| pairsense450 | 450,000 | 22,811.89 | 57 + 14 matched |
| resident1800a | 1,800,000 | 28,369.64 | Reference |
| resident1800b | 1,800,000 | 26,845.74 | 57 + 14 matched |
| paircontrol1800 | 1,800,000 | 27,459.55 | 57 + 14 matched |
| pairdomain1800 | 1,800,000 | 27,276.67 | 57 + 14 matched |
| pairsense1800a | 1,800,000 | 26,939.88 | 57 + 14 matched |
| pairsense1800b | 1,800,000 | 23,311.66 | 57 + 14 matched |
| pairsensetrain | 90,000 | 11,370.80 | 57 + 14 matched |
| pairsensestress | 90,000 | 13,553.81 | 57 + 14 matched |
| pairlatch450 | 450,000 | 21,214.96 | 57 + 14 matched |

## Gates

- sustained_repeat_speed: FAIL
- every_operational_and_witness_check: PASS
- training_packet_exact: PASS
- post_warmup_memory_plateau: PASS
- ledger_hard_cap: PASS
- domain_differential: PASS
- sensing_differential: PASS
- weights_and_other_authorities_unchanged: PASS

Training events: 91,519; exact stream: True.

case 0 exact 20000 paired_quotes 40000 matched_paths 1012722 independent 0 peer 1012722
case 1 exact 20000 paired_quotes 40000 matched_paths 297637 independent 78829 peer 297637
case 2 exact 20000 paired_quotes 40000 matched_paths 919304 independent 0 peer 457915
PASS: 60,000 received transitions; independent asymmetric domains and cross-lane divergence, submillisecond bursts, gaps, clock/count retirement, exact full and sparse views, every persistence/executable field

PASS: 44000 exact 264-field sensing/topology fixtures, dense bursts, irregular gaps, price/spread ties, Coinexx received quote tape

## Limitations

- Full-plane same September Coinexx interval, not proof of profitability or walk-forward performance.
- No training fitted; external training stream checked against parent prior receipt.
- Both flat-account kernels (dynamic eligibility and latched event scheduling) passed 450k output comparisons but regressed short throughput; neither is in the selected candidate. Latched variant stopped at 450k because of the speed gate.
- 120s / 1200 quote hard caps apply to real trading ledgers; other inherited market geometry uses separately bounded windows; no new raw historical archives.
- Counts are cumulative work, not concurrently resident rows.
- Only both sustained repetitions exceeding both prior peak and same-host fresh parent may qualify as an engineering speed advance.

## Remote artifacts (Drive readback SHA-256 verified)

- Research ZIP: https://drive.google.com/file/d/1LIOxiF63ZtrLxL1OIzsoKlqrq8rZzswB/view — dea7cf346ef6ebf42c7419632e4708fc0a418ef1c0f3dd4698b4a0284a654ded
- QC ZIP: https://drive.google.com/file/d/1ijccxomLo8WffWflqj8GpnN_yMIxOWH7/view — 9dd05128b270a5b2a63bbb79375272d7eea55ad034026acac1727f93db48c19d
- Parent archive SHA-256 verified unchanged: 54920663f2617a9ea144b598d0143dc189219db6e1d987e3226de4e77e93e571

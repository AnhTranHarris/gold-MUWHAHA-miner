# Native Triple Ledger paired trailing redesign — 2026-12-19

Predecessor: `carson/triple-ledger-native-protection`, commit
`9f48eb1b8c04431b2ee48eb463f61391f675e05d`. This is an additive candidate,
not a new approved trading system, and not a directional or profit training run.

- Native actual and independent corrective control accounts each own their
  positions, cash, hold contracts, protective events, and release decisions.
  They share one received-quote clock, immutable model parameters, exact common
  HFT and PLERCI inference results, and a linked offer identity. Only actual
  settlements publish to the Actual Ledger. The Maximum Profit and Maximum
  Loss virtual objectives remain independent from both trailing accounts.
- Original mode 4 variant 7, original four BUY/SELL × actual/corrective
  trajectory forests (SHA-256 9c73428c2a2b7132fd7275608c7c49e6a278c04d270e74b545cd274b2ae6c536).
  No generalized replacement. Seven original reservation-state BUY/SELL pairs
  and the genuine original direction enter the 40-coordinate context.
  Source packet identity is decision quote d; fill-receipt gap qualification is
  consumed before execution at d+1, never by the preceding broad prediction.
  The reference producer reads causal quote prefixes and emits a watermark;
  it never loads archived trade decisions. The broad direction is unchanged on
  overlaps. Selected source-only opportunities are added, not discarded.
- No fabricated score for broad-only candidates outside the R99 original
  source domain; those retain full existing protections and the original
  observation path, not mode-4 authority. Both accounts independently settle;
  the observer's qualified episodes are delivered after both accounts advance;
  maturity requires a strictly prior settlement and one-second separation.
- Expired 120-second trail observations are excluded on access; native cell
  retention is swept each second, and reliability witnesses expire by event
  time with exact reconstruction of the original three time-decayed moments.
  Historical diagnostics go to append-only files in batches, not a growing
  observer episode list. This does not alter the frozen model or longer market
  sensor lookbacks.
- Identical input computations share only their mathematical output, not
  account decisions. Independent per-lane release receipts use the original
  release policy. Preserve the prior hard age/latency, event routing and
  single-position 0.01-lot engineering constraints.

Run `./reproduce.sh /path/to/triple_ledger_cumulative` in the restored native
source recovery tree (original Coinexx September data and pinned predecessor
assets already available). `grade.py` compares exact outputs against the
previous protected receipt, verifies streaming/chunk invariance, and compares
original R99 packet and trail context values. The broad-only 90k runs measure
the expanded native lifecycle; live-source checks measure a different scope
and must be reported separately. They still use the inherited reference
source producer, not a high-throughput native R99 producer.

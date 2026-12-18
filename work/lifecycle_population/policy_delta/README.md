# Triple Ledger: exact V8 policy delta (2026-12-17)

Parent: `c3a0063ba8f5eb2f1382b65aec5bf90002d409aa`. Additive engineering
candidate on top of the complete source-compaction runner. No trade policy,
model weight, lookback, direction, entry rule, or downstream lifecycle is
removed or replaced. Keep the parent executable available for rollback.

## Targeted CPU defect

AOVL's V8 stage previously recreated arrays from the entire independent
source-probe history, then replayed all six original router and two expert
policies in each of the two modes to predict the latest event. Even though V6
and V7 had incremental replay overrides, V8 did not. The same source history
was processed repeatedly, including when only one new decision arrived.

The generated header extracts the original numeric row-step expressions and
memory implementations. A connection-owned native state now commits each
unique prior fill once. It keeps the last fill speculative (the source clock
can lead the Actual decision by one quote), reads only matured witnesses at
the original 32-second eligibility threshold, keeps each policy's independent
BUY/SELL and specialist state, and preserves original bundle transitions and
slot admission. Speculative evaluation uses a bounded state copy instead of
constructing or reprocessing the full history. No new raw trade archive is
introduced. Copy-on-write protects independent engine clones.

The original full-prefix V8 reference is available only for explicit
engineering parity mode. The uninstrumented runtime does not call it.

## Reproduce

From the parent recovery workspace:

```sh
D="$(realpath work/lifecycle_population/policy_delta)"
python "$D/build_candidate.py"
TL_V8_DELTA_PARITY=1 TL_SOURCE_TRACE=1 "$D/launch.sh" january "$D/new_parity" --prefix 30000
TL_DELTA_REFERENCE=1 "$D/launch.sh" january "$D/new_parent" --prefix 100000
"$D/launch.sh" january "$D/new_delta" --prefix 100000
```

The original profile and both operational candidates use the same chronological
Coinexx tape and existing baseline settings. No archived trade opportunities or
future quote features are supplied. The candidate retains the 120-second
operational ledger window. The synthetic three-bundle test compares the exact
router and expert outputs against their original C++ libraries.

Qualification is not a promotion to live execution, and an equal negative QC
P&L is retained rather than optimized away. V6/V7 input packing and other
V9–V11, V5/local and analog memory matrices remain potential acceleration
targets; preserve their real source policies, maturity and cross-bundle
carry instead of truncating their evidence.

## Measured engineering result

The complete 100,000-quote run improved from 1,359.12 to 1,387.94 quotes/sec
(2.12% single-run throughput gain). All 121 completed settlements, opportunity
counts and native receipts match the compact parent exactly. The isolated
synthetic benchmark of the router/expert path used 5,000 source rows and 100
final decisions; it matched all 6,400 compared fields and measured 123.2x
faster policy evaluation including incremental state copying. That isolated
speedup is not the speedup of the entire trading engine.

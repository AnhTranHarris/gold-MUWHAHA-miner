# V5–V11 source-event architecture plus strict finite V5 adaptive evidence

Protected structural checkpoint: 7c855cfc2f238d743e22715d56bcf641cd4e10bb.
Preserves the previously validated R62/V13 one-hour finite adaptation.
A **research candidate**, not promoted to live or MT5 deployment.

## Native event path

The earlier structural redesign replaced raw V5 teacher payloads (240 doubles)
with already-issued 25-double likelihood and local economic coordinates.
The new owner emits only newly matured identity-ordered evidence. No 512-row
maturity prefix, no rewind, no duplicate raw predictor calculations or byte-key
cache; delta clears after both authorized consumers have received it. The same
source probe's actual label matures through the inherited 32-second eligibility
contract; validity checks and both BUY/SELL labels remain unchanged. A future teacher, arbitrary reversed source chronology or incomplete delivery fails closed. The native pre-fill source clock can legitimately evaluate quote j before the entry owner requests frame j-1. The source packet includes preceding quote timestamp and the prefix count already maturity-eligible at that timestamp. V5 processes that prefix first, then seals the current quote and journals only aggregate cells changed by current expiry or teaching. A read-only j-1 view uses those copy-on-write cells. It cannot rewind state or admit a teacher only available at j. No full journal, historical prefix or old raw features; any earlier request fails closed.

V5 main likelihood and local economic authority keep their own cells, counts,
residuals and original decay factors (.99, .999 global, .985 local). The finite
engine retains only compact statistical impulses (184 bytes main, 64 bytes
local) with source fill age under 3,600,000 ms. At the exact boundary, subtract
that contribution with its original subsequent-event decay weight. Empty cells
are exactly zeroed. New decisions never reconstruct a historical prefix, and
late evidence beyond the horizon is counted and discarded. The old V5 undo
engine has been removed from the runtime bank; only the independent R4 book
remains in that inherited library. Direct evidence expiry does not imply that
earlier decisions cannot indirectly affect later causal outcomes.

Distinct specialist functions and directions are retained:
- V5 sequence, static/context expert and cooperative adaptive authority, 32
  economic prototypes, three transition clocks.
- V6–V8 original static heads and native stateful policies; feature packets
  share pure basis and normalization work. V7 narrow/broad specialists and
  V8 two distinct opportunity/robustness modes remain.
- V9 existing native graph and finite policy boundary remains unchanged.
- V10 four unique score families feeding the original named routes; actual,
  virtual and rank projections computed once per mode. Full and sliced native
  linear reductions kept separate for exact inherited numeric semantics.
- V11 two separate trained analog libraries, grammar, ridge books and meta
  heads. The shared query norm and native normalization do not merge models.

The original specialist nonlinear NumPy/BLAS precision contracts remain
where necessary. Source execution is not yet completely C++; V6–V8 native
policy decay tails, native Frame/Probe research spools, older R4 clocks and
other specialists remain separate behavioral/retention redesigns. No arbitrary
calendar model selection, no fitting, no performance or walk-forward claim
from historical exactness, no live authorization.

## Build and QC

Use the pinned top-level restore entrypoint. Rebuild only in a private stage:
```bash
python build_owner.py /protected/runtime /fresh/stage
g++ -std=c++17 -O3 -ffp-contract=off -shared -fPIC packet.cpp -o packet.so
g++ -std=c++17 -O3 -ffp-contract=off -shared -fPIC v5_window.cpp -o v5_window.so
g++ -std=c++20 -O3 -ffp-contract=off -shared -fPIC ../resident_inference/bank.cpp -ldl -o ../resident_inference/bank.so
python test_window.py /verified/structural/lineage/resident_inference/bank.so
```
The data format between the owner and resident callback changed: require
the matching binary and manifest. Do not run an old callback against the
new owner. Test_window requires the protected legacy structural checkpoint
bank for the pre-expiry equivalence test. Check mode compares every touched
new scalar packet to inherited equations and the V5 finite state to an
independent direct-sum oracle. The one-quote view is tested independently with expiry and a newly received teacher exactly at the newer frontier. The previous-view check permits only the actual preceding quote ordinal and timestamp. Full receipts include actual trading
artifacts, uncertainty, and measured timing rather than projected speed.

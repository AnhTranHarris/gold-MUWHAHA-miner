# Triple Ledger — rolling 120-second correction, 2026-12-17

Separate engineering candidate, not production promotion. Parent Speed10 selected;
Speed12 recovery kit supplies the source/runner context. The live three-book
raw-record horizon is 120,000 ms inclusive, using chronological fill timestamps.
Actual realized settlements and each independent BUY/SELL virtual maximum-profit
and maximum-loss record use the same cutoff. Old rows cannot feed live forecasts;
stable absolute ordinals survive expiry. No forced position close is introduced.
An existing unresolved trade may retain settlement-only state after the boundary;
it is excluded from live reads. The independent settlement journal is for MT5-like
investor reporting, not recycled into R99 forecast inputs.

Native specialist, cooperation, route and advanced-source book scans respect the
boundary; existing long-clock columns retain their input shape but saturate at
120 seconds. The R99 receiver restricts raw book evidence to the same fill-clock
window, and offer retrieval to the latest 120 seconds. The source-offer teacher
retains its inherited 125-second causal maturity embargo separately. Source
teacher histories and other derived/pending interfaces are not yet universally
physically bounded; do not mistake this for proof of all-system memory compliance.

Restore the pinned parent sources, then run `python build_candidate.py` in this
directory; it rebuilds an isolated overlay without modifying the parent. The
native synthetic test uses the generated headers:
```
g++ -O2 -std=c++17 -I native_overlay/parent/dual -I native_overlay/parent/third_ledger test_native.cpp -o test_native
./test_native
```
The launch script runs the 30,000-quote engineering smoke test with the existing
Coinexx chronological transport. See launch.sh for required artifact paths.
Never substitute an archived trade population for engine input.

QC: separate synthetic 349-anchor test passed inclusive expiry, expired access,
all three books, gap settlement, and resident-window behavior. January first
30,000 quotes: 223 matched offers, 66 entries, 65 settled, 63 expired, 3 live
anchors, maximum 4 resident anchors in both actual/profit and loss stores.
Original settlement journal remains intact. Cash change -$13.43 versus parent
-$10.18; volume unchanged. Existing inherited Max Loss entry authority remains
zero as in the selected baseline; this was not a new selection. Four-sample
per-book/side fit minimum was not reached; no newly fitted R99 book-side heads
were observed in this QC. The delayed source teacher ran 93 times. Preserve
minimum evidence requirements and all inherited specialists; develop causal
bounded learning support rather than extend the raw horizon or manufacture
samples. Full nine-month and live-demo validation remain outstanding.

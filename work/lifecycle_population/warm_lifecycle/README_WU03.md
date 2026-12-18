# Warm lifecycle WU03 — bounded native menus and shared report transport

Parent: WU02 commit `161c1d96dc14234060b64574e07981d7109adacb`. Keep the parent control intact. This is an engineering candidate, not a newly approved speed build.

- C++ sparse resident HFT07, HFT09, and PLERCI menu vectors retain every immutable side-specific mature row until it is durably delivered, then retire only anchors strictly older than 120 seconds. Preserve stable native identifiers, cumulative row counters, original maturity rules and all order decisions. SQLite report commit and atomic, fsynced lossless menu archive must precede retirement. Native peak payload 1,491,216 bytes (excluding map/allocator overhead), versus control's cumulative row payload lower bound 5,366,240 bytes. Peak 1,126 of 6,470 published rows; 5,672 retired, 798 resident at terminal. 492 of 524 published side anchors retired.
- Python bisect finds eligible fills without reconstructing every historical array. Bound the original 14-second protection cadence with the preceding fill needed for last-entry age; no future quotes or feature changes. Reuse the first already-completed Plerci bind (83 repeated binds avoided), 32,480 historical fill copies and 7,683 cadence rows avoided. Reuse exact native scratch arrays; still copy immutable delivered records. In final trial defer history packet copying until actual evidence delivery; bounded 8,192-entry cache stores only exact serialized integer report keys, never model state or decisions. 144,436 hits and 8,743 misses. Keep original type encoding and duplicate/conflict checks. The 83 faster ZIP-level menu archives are durable and all 1,660 underlying array fields exact; archive bytes increased from 1,746,598 to 1,771,724.
- Both completed trials: same 30,000 contiguous August ticks, 267 offers, 41 settled trades. Trade bytes, all 17 native output arrays, 83 menu files and 1,660 fields, 5 early-exit export shards and 85 fields, 87,015 research records plus 870 shared lane packets and 225 committed frontiers, 3,685 derived account evidence records, original lifecycle receipts and canonical HFT receipts exactly equal to WU02 control. SQLite integrity checks OK. 1,000 boundary fixtures and 3,013 typed disk-key fixture records exact.
- Serial receipt-clock results: WU02 control 348.59 q/s, WU03 sparse+durable 322.51 q/s, WU03 with report key cache/deferred copies 339.11 q/s. The latter recovers 5.15% vs the first trial but is 2.72% slower than control; no speed promotion. Include total process clock and post-first-125-quote rates in QC. No inference weights, live arithmetic, side-specific heads, authority, thresholds, or rounding changed.
- First candidate trial aborted because the inherited timing wrapper exposed an unrelated module namespace; fixed by unwrapping original method and retaining timing instrumentation. That incomplete run is excluded.
- Scope: actual Coinexx 30k August chronological engineering replay; not a nine-month performance or walk-forward validation. Other historical callback/report arrays and full-population durability/runtime capacity remain to be measured. No model fitting, shadow-teacher leakage or change in operational policy. The 120s native virtual-menu residency change is candidate-specific; no quote-sized month arrays were eliminated in this work.

## Reproduction

Restore WU02 and its pinned parents (original tapes and original model artifacts); local execution root unchanged. Compile the isolated C++ binary:
```bash
python work/lifecycle_population/warm_lifecycle/build_menu_bounded.py
```
Run serial control with the WU02 flags:
```bash
TL_WARM_STAGE=rolling_delivery TL_HFT_CANONICAL_MENU=1 TL_HFT_SHARE_LIVE=1 TL_RESEARCH_SPOOL=1 TL_BOUNDED_FINAL=1 \
bash work/lifecycle_population/warm_lifecycle/launch.sh --month 8 --engineering-prefix 30000 --out "$PWD/wu03_control"
```
Run candidate with same flags plus `TL_MENU_EFFICIENT=1 TL_MENU_BOUNDED=1`; final candidate additionally uses `TL_MENU_REPORT_CACHE=1`. Use a new output directory each run. Do not enable native retirement without the disk-backed rolling delivery mode. Compare with `compare_menu_efficiency.py CONTROL CANDIDATE`. Tests: `test_menu_efficiency.py`, `test_report_key_cache.py`. Full binary/database files can be regenerated on the original pinned tape; no raw market data duplicated. The compact Drive delta includes the actual candidate binary, receipts and native output witness. Source changes and receipts on the dedicated GitHub branch only.

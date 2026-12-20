# Shared Native Computational Evidence Plane — candidate 01
**Status: compiled, isolated component parity verified, not promoted.**

Protected parent: `6f57b5a94afd0c0b6e92d18743c26cf896aa6510` (single native execution owner). This is an additive source producer overlay, not a new EA, replacement classifier, training cycle, or independent account.

## Mission and invariants

Full inherited Triple Ledger redesign: faster genuine trading intelligence, additive and cooperative adaptive intelligence, genuine walk-forward survivability. Preserve Actual, Maximum Profit and Maximum Loss, the hard 120-second rolling operational ledgers, six independent BUY/SELL specialist lanes and 24 reciprocal pathways, frozen WHATIF V5 + R03 lineage, real-quote causality, original distinct time-window definitions, eligibility and gap handling, exact next-quote fills, 5/15/30-second directional grading, single authoritative owner, Advanced Hold, Profit Exit, trailing, early exit, account survivability, HFT/PLERCI/watchdog. Do not turn a candidate into an order via a new gate. No fitting or training performed.

## Implemented

- R5A/R5B: shared vectorized original basis and one native bid/ask ordered-path packet for both sides; each separately fitted original coefficient and scoring head still executes in its original layout. Strict one-use R5A→R5B callback packet, pointer/ordinal/feature identity checked. R5CDE consumes its unchanged R5B parent. No new policy.
- V10: native strided timestamp-prefix query computes only the latest four causal density coordinates (5s, 30s, prior interval and 30s age). Binary search preserves strict comparison and handles earlier-frontier requests without replaying density history. V10 original model/scoring and V10/V11 native policy state remain intact.
- Shared per-owner, sealed 30-second trajectory packet: one ordered bid/ask pass yields distinct original V9, V10, V12, V16, V18 and V19 outputs. Strict next quote beyond horizon needed; independent sentinels, peak ties, gaps, 1/3/5/10/20/30 second morphology, first passage, path area, excursions retained. V13/V14/V15/V17 use the same immutable three-coordinate peak witness and their respective maturity clocks. V20/V21 continue inheriting original matured V19/V18 output. Unsealed neighbors still use the original partial-path oracle; no cache leakage.
- V15/V17 share identical 84-coordinate topology, and V18/V21 share identical 96-coordinate morphology, keyed by absolute quote ordinal and local view origin. Two-slot geometry caches; sealed witness cache never retains a fill older than 120s. This does not limit approved market-sensing lookbacks or collapse economic ledgers.
- Probe fill/15s/30s time-only agenda; due IDs sorted in original event order, duplicate identities retained. True path-sensitive transitions, stress checks, protection and owner still receive every quote. V19–V21 skip only their empty reservation loops, not observation/maturity logic.
- V9–V11 dispatch earlier-frontier path before the duplicated static calculation. Keep original earlier-prefix fallback; instrument rewind counts rather than assuming it is a measured dominant cost.
- Native stage counters/timing via `TL_UPSTREAM_PROFILE=1`; profile and comparison modes are not throughput qualification. `TL_EVIDENCE_CHECK=1` runs complete R5 frozen field comparisons and full V10 static callback comparison when all model/runtime dependencies are available.

## Grade

See `grade.json`. All 11,001 native-clock decisions in nine 90,000-quote real segments (810,000 quotes, January–September, common offset 5,015,135): R5 6,677,607 exact output fields, no packet difference; 67.32s reference vs 12.27s candidate (5.49× isolated; R2 scan excluded). V10 density 7,038,209 full-prefix row evaluations represented vs 11,001 native tail rows; 44,004 exact scalar fields in the reference-equation check. Sealed trajectory 3,028,203 exact fields, plus 164,661 peak, 1,848,084 topology and 2,112,000 morphology comparisons. Probe agenda stress with same-quote duplicate identities: 1,739,992 original per-pending-item polls vs 35,505 due-item visits, exact schedule. No claims of actual full-engine cache hit rate or end-to-end speed. Reproducibly built and loaded the single-owner source engine with all six already-optimized native view scanners and ten critical inherited exports.

## Build and grade (reproducible, private stage)

The inherited runtime must be the protected source tree, not a previously patched tree. Assemble the parent generator/runtime modules as siblings as the parent owner scripts expect (repository splits some modules between root and research; use the pinned parent, not unrelated latest files). Set `LINEAGE` to that assembled directory.

```bash
python build_candidate.py "$PROTECTED_RUNTIME" "$FRESH_STAGE" --lineage "$LINEAGE"
export TL_EVIDENCE_LIB="$FRESH_STAGE/density.so"
python test_r5.py "$PROTECTED_RUNTIME" "$RAW/month09.bin" --events 100000 --receipt r5-sep.json
python test_density.py "$RAW" --receipt density.json
g++ -O3 -std=c++17 -ffp-contract=off -I"$FRESH_STAGE" test_native.cpp -L"$FRESH_STAGE" -l:v9_scan.so -l:v10_scan.so -Wl,-rpath,"$FRESH_STAGE" -o test_native
./test_native "$RAW/month09.bin" 5015135 90000
```

Build is fail-closed against `input_sha256.json`, with copied generator code and symlinked read-only inherited data and explicitly replaced staged code files. Original protected source is never edited. Run native test for months 01–09; R5 test for each month likewise. The test uses the original source-exact R2 feature scanner so timing excludes that scanner. Probe agenda test additionally injects duplicate clock identities to grade ordering.

When the original compiled model banks/owner binaries and Python dependencies are restored, use the original full owner harness, substituting only the candidate source producer:

```bash
export TL_EVIDENCE_LINEAGE="$LINEAGE"
export TL_INHERITED_RUNTIME="$PROTECTED_RUNTIME"
export TL_EVIDENCE_BINARY="$FRESH_STAGE/engine_aovl_evidence_owner.so"
export TL_R03_GOVERNOR=1
TL_EVIDENCE_CHECK=1 TL_UPSTREAM_PROFILE=1 python run_candidate.py --n 8000 --chunk 317 --tag evidence_qc8k
python run_candidate.py --n 90000 --chunk 317 --tag evidence90k
```

Use parent `single_execution_owner/grade.py` against both candidate and parent control under identical flags. Compare all source offer identities, both directions, recipient policies, source/actual/max-profit/max-loss book identities and complete actual-order lifecycle/report artifacts; account, order, R61, H06, HFT, PLERCI, release, trail, loss and peer artifacts must preserve exact behavior, not just profit. Check two chunk sizes and cold-start horizons. Report end-to-end quotes/sec measured over same tape and regime, not sum of isolated speedups. Do not promote if lineage, chronology, fills, output parity or 120s cap fails. Do not train or start the 71,794,750-quote population until parity qualification and user-approved baseline are satisfied.

## Still open

Full owner execution and 90k end-to-end throughput are not verified in this environment: native owner/compiled source graph/packet/resident banks and model dependencies LightGBM/Numba are absent. No performance promises or claimed trading profitability. Native V10/V11 fallback histories and remaining active price-dependent scans need measured exclusive profile; do not generalize the specialist models or remove approved lookbacks to meet the 30,000 q/s target. The protected parent remains rollback.

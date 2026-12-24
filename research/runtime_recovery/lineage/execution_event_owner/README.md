# Cooperative native execution / chronological evidence delivery

Research checkpoint, 2026-12-23. Protected parent Git commit `c902e4b0fb7e1f0ff365f044fa8773be078df903`; parent archive SHA-256 `9a03ec0e0d7e679679550a361a0735d00e8083e2afe5f18c086be91796088a40`. The parent remains an independent rollback. Model banks, source model authorization and the inherited specialist feature/authority definitions are not refitted or replaced here. The existing 120-second ledger fill-age contract and raw-market horizon remain unchanged.

## Native ownership boundaries

- `PairVirtualDelivery` publishes an event-local witness for each independent virtual profit and loss path. The actual lane consumes it only under an exact identity, received-quote, timestamp, side/units and executable-price match. The actual prefill calculations retain their previous-state view. Differences execute the original independent branch; no economic outcome or model policy is shared merely because inputs look similar.
- `CanonicalBookView` shares a current ledger read view only on a certified identical lifecycle frontier, splits on divergence and can rejoin only at a verified empty frontier. It reuses the source decision view at the exact same decision frontier. Separate actual, profit and loss responsibilities remain.
- The HFT07 owner uses the inherited anchor-crossing/time-bucket gate. `H7ForwardPath` continuously maintains the original path-dependent action menu, first-hit order, delayed executable outcomes and tie order instead of visiting historical quote prefixes. Pending maturity is directly identified with a deadline guard. HFT09 uses its original event readiness; no opportunity is throttled or skipped for speed. The original history traversal is retained only as an independently executable diagnostic oracle.
- `OrderReceiptOwner` keeps mutable records only for outstanding orders; sealed records flow to a buffered research output spool. The spool is an append-only receipt interface, not a trading-state retrieval mechanism. Native reporting exports the original rows in the original order. Shared input storage is not duplicated between lanes, and unused score arrays are removed.

## Quality gates and limits

The isolated parent and candidate are run on the same real quote tape and identical initial conditions. `grade.py` compares 29 stable output hashes and all non-timing fields in the three execution/source summaries. A 5% relative throughput tolerance and the absolute 30,000 quotes/s gate apply; neither exactness alone nor a local specialist timer authorizes promotion. `EXECUTION_FRONTIER` provides process RSS and resident native record counts every 50,000 quotes. The sustained RSS check uses four early and four late post-warmup samples, starting at 250,000 quotes; both median growth and growth per million quotes must be <=64 MiB. This engineering tolerance is an explicitly chosen diagnostic guard, not a proven live memory bound. Training data and reports are not used as live evidence.

The 450,000-quote comparison is an exact regression witness, not an economic or cross-date qualification. The 1.2 million-quote run is a sustained candidate stress replay, not a full independent parent comparison. A separate synthetic/real-prices HFT07 oracle test and deliberately diverging paired-virtual-state test verify the new mechanisms. The full actual/corrective policies need deliberately divergent market/replay coverage as well. Earlier historical architecture and its recorded research limitations still apply. See `receipts/execution_event_owner_receipt.json` and its associated logs for the measured gate outcomes.

## Rebuild in a fresh isolated stage

From this archive, with the pinned Python dependencies and inherited authenticated runtime/tape available:

```bash
python lineage/cooperative_policy_owner/rebuild_execution.py /path/to/protected-runtime /path/to/fresh-pair-stage
cp /path/to/fresh-pair-stage/engine_native_trailing.so execution/engine_native_trailing_owner.so
python lineage/single_execution_owner/build_owner.py
python seal_candidate.py
python restore_and_run.py --runtime /path/to/protected-runtime --work /path/to/fresh-verification --verify-only
python restore_and_run.py --runtime /path/to/protected-runtime --work /path/to/fresh-run --offset 5015135 --n 450000 --chunk 317 --tag candidate450
python lineage/execution_event_owner/grade.py --reference /path/to/reference --reference-tag reference450 --candidate /path/to/fresh-run --candidate-tag candidate450 --plateau-log /path/to/sustained.log --out grade.json
```

The grader exits 1 for output regression, 2 for an unpromoted research candidate, and 0 only if all measured gates pass. Rebuild and seal must never change the protected parent. Existing pinned external dependencies and model eligibility still apply. No MT5 EA or live trading qualification is represented by this archive.

Remaining structural target: replace absolute opportunity-indexed source frame/adviser arrays, downstream identity/frame arrays and replay-wide research accumulation with bounded active evidence slots and explicit receipt sinks; audit authority ownership at actual consumers before deleting anything. Profile broad prediction and the whole source inference owner under identical workloads before attempting further local arithmetic changes.

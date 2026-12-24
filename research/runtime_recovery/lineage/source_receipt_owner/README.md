# Source adviser active evidence and diagnostic separation

Research checkpoint, 2026-12-23. Parent commit `540535788730637149210e896cbb4875296e1a39`; parent archive SHA-256 `0a76d224f550775697c8d77cbd4332357e1fcc56fe3dd04695fb60ba0c0430c5`. Preserve the parent as rollback. No model training, coefficient changes, admission changes, new horizons, or universal specialist replacements.

## Active evidence owner

* Four original specialist contexts (profit on profit, loss on loss, profit on loss, loss on profit) previously allocated a 1,112-byte context per source opportunity, and `hgroute3::Connection` allocated a 2,808-byte row per opportunity. Those contexts genuinely provide conditional directional/economic evidence, so the models remain. `ActiveSourceRows` retains the exact previously published rows only while the matched fill belongs to the corresponding active ledger, plus the current opportunity. Unmatched prior offers disappear at the next eligible invocation; a prior offer cannot produce a delayed pre-fill publication, because a matched source fill is delivered by the source owner during that same next received quote. Optional independently eligible adviser lanes may skip an unavailable offer; its context is never fabricated. Absolute IDs, original similarity, independent heads and source-age limits are retained.
* Trace buffers are current-event only in the compact source ABI; dense reference clients remain supported. One current 84-coordinate topology is reused by the reciprocal bank and four specialist decisions, without changing the original geometry. The Python adviser packet keeps its initial four-slot allocation (only slot zero is used), instead of historical frame, state, adviser and loss-adviser growth; receipt counts use exact native publication counters. Explicit diagnostic reference mode continues to use dense ABI.
* The Python packet rewrite references the original module globals, not a copied globals dictionary. This is essential because the authenticated native adviser is installed later by Packet.install. The normal run asserts all eligible source offers received that native delivery; a preliminary candidate with the old global snapshot was rejected.
* Paired trailing-source frame ownership is a shared sparse map; the immutable 16-coordinate source frame is stored once for either side. Its lifetime is exactly current paired transition and any currently open actual/corrective position; both execution lanes share the same lookup, while their economic state and policies remain independent. `deliver` processes matured observer episodes before retirement. No broad-only frame is fabricated. The full order identity buffer and research ledger spool are unchanged; they are residual research transport, not evidence for retired trades.
* `SourceQCStream` writes exact NumPy binary receipts sequentially. No Python list of historical feature tuples or final whole-run conversion is required. The research output is sealed by patching only its fixed-size header, never read as trading input. The file is deliberately a research receipt, not the trading bot's operational ledger.

## Diagnostic separation

`--lean-replay` now excludes the inherited H06 diagnostic shadow scans, broad R99/R61 basis checksum and the disconnected driver's separate R61 diagnostic inference. The driver's RGeometry retains the exact market reason clock and its two relevant windows, but no longer processes the unused DC coordinates or the two additional diagnostic windows in lean mode. The active source R61 and R99 specialist heads, both economic ledger channels, actual/corrective policy, downstream protections, timing and causal authority remain on. Full-diagnostic mode remains reproducible and must preserve all 29 stable output artifacts. Lean mode is graded against full reference over all 26 non-diagnostic stable artifacts, the five trading columns of each broad decision, and non-diagnostic summary fields; only the documented diagnostic output and counts may differ.

## Reproduce

From a pinned dependency environment, with protected inherited runtime and authenticated tape separate:
```
python lineage/chronological_delivery/build.py /path/to/fresh-source --runtime /path/to/protected-runtime
cp /path/to/fresh-source/engine_aovl_native_retention.so candidate/engine_aovl_historical_independence.so
python lineage/cooperative_policy_owner/rebuild_execution.py /path/to/protected-runtime /path/to/fresh-pair
cp /path/to/fresh-pair/engine_native_trailing.so execution/engine_native_trailing_owner.so
python lineage/single_execution_owner/build_owner.py
python seal_candidate.py
python restore_and_run.py --runtime /path/to/protected-runtime --work /path/to/fresh-replay --offset 5015135 --n 450000 --chunk 317 --tag candidate450
python restore_and_run.py --runtime /path/to/protected-runtime --work /path/to/fresh-lean --offset 5015135 --n 1200000 --chunk 317 --tag candidate1200 --lean-replay
python lineage/source_receipt_owner/grade_lean.py --reference /path/to/full-reference --reference-tag reference1200 --candidate /path/to/fresh-lean --candidate-tag candidate1200 --log /path/to/lean.log --out grade.json
```
`test_active_rows.cpp` tests one million chronological offers with independent availability and multientry ledger retention; `g++ -O2 -std=c++17 test_active_rows.cpp -o test_active && ./test_active`. The unit uses synthetic identities only and is not a trading simulation. The NumPy writer must reproduce exact `np.save` bytes; all fixed diagnostic streams are also hashed in full regression. See receipt for actual measured gates.

## Limitations

The research engine continues to stream detailed order, lifecycle and related reports to disk for parity; a production receipt sink with bounded outstanding state and aggregate-only diagnostics has not yet been fully implemented. Skinny paired identity arrays, source receipt/union/journal arrays and gap transport still scale with population in research mode. Complete memory plateau, absolute speed, diverse active-policy testing, cross-date model availability, economics, full population and MT5 qualification require evidence; do not claim by inference. The reference September replay also stops executing new settled trades after the first 450k quotes, so the 1.2m test is a storage/chronology stress, not sustained profitable trading validation.

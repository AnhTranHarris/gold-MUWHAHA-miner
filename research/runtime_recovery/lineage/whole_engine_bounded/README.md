# Whole-engine bounded execution / cooperative path owner

Parent: 400c4aa715ed83cf356e451ce6ee50444c9c7445. This is a research checkpoint, not a live EA or a throughput promotion. Read `receipts/whole_engine_bounded_receipt.json` for measured comparisons. The sealed parent is preserved.

## Ownership and causal contract

- Replace both lane-wide dense historical packets with one current publication per lane. Preserve independent actual/corrective authority, orders, lifecycle, realized economics and receipts. The reference ABI remains available explicitly for diagnostic use.
- Context records use chronological identity FIFO, evict only when decision age exceeds 122 seconds (two-second source-fill eligibility slack; the inherited three-ledger 120-second fill-age horizon is unchanged). Missing active context is a hard failure, not a synthetic fallback. No periodic state renewal.
- Begin paired capacity at 512 issued identities and grow by demand. Preserve HFT07's independent native live menu pointer during rebind. Skinny identity/index and required execution receipt arrays still scale by issued opportunities; this is not yet a constant-memory live EA.
- Source tape is a read-only research mapping, with only the received prefix exposed to native incremental source owner. Prefix growth fails closed if pointer or frontier is invalid. No full quote-capacity allocation and no copy of the prefix each chunk. Current source packets and active contexts replace source-side dense packet storage in the normal path. Explicit `TL_COPY_SOURCE_REFERENCE=1` selects copying/reference transport for diagnostics. External tape and output journals are research artifacts, not a new live historical feature archive.
- V6 monotonic run calculation, V7 common directional sample lookup, V8–V10 exact composable 16-increment block state, V11 direction-specific transition histograms, V15 shared 17-node sample windows, V16 common market windows preserve each inherited feature coordinate and distinct inference head. Cache size 34,072 bytes independent of replay length. Use the existing 1024-increment limit and one-hour raw market frontier; no new historical depth. Existing V12–V14 distinct policies and continuous finite statistics are unchanged. No fitting or model parameter changes.
- Remaining source offer/adviser and identity index arrays, compact gap transport, paired skinny state and research output journals require separate consideration before claiming constant bounded memory. Compact four-hour summaries and inherited calendar/frozen authorization are not changed here.

## Validation

The exact feature test (`test_path.cpp`) compares inherited V8–V11 against the composable native cache, bit-for-bit. The isolated feature oracle (`feature_oracle.cpp`, compile -DNEW against this reciprocal directory and without -DNEW against the parent) fingerprints V6–V16 plus Market outputs on the same received sequence. Use C++20 with the existing native compile flags. Whole-engine receipt compares stable binary and JSON outputs, not wall time or instrumentation metadata. A preliminary paired growth build was rejected because it rebound HFT07's live hold menu and altered one execution; the corrected owner preserves that pointer and the full regression gate was rerun. No inference from one September interval to walk-forward profitability or MT5 deployment.

## Reproduce

Install the pinned runtime dependencies; restore from the inherited verified root and use its exact pinned September tape. `restore_and_run.py --runtime <inherited-root> --work <new-work-directory> --offset 5015135 --n 450000 --chunk 317 --tag verified450`. The sealed archive includes the compiled Linux candidate, not the base runtime or tape. Native rebuild entrypoints: chronological_delivery/build.py, native execution build and single_execution_owner/build_owner.py/build_engines.sh. See pinned manifests and upstream lineage for all inherited assumptions.

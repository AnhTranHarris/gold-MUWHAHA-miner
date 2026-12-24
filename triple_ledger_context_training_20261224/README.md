# Context-owned execution, native V11 packet, external maturation — 2026-12-24

**Unpromoted engineering checkpoint.** Full inherited development plane remains the default. The normal binary does not fit models, produce training data or retain additional trade history. Production/serving and research-only transport are deliberately distinct. The target remains 300,000 quotes/s; 30,000 remains an intermediate gate, neither met.

## Structural redesign
- Replace 83-field exchange-on-entry/exit of legacy globals with one explicitly scoped per-thread direct context. Compiler declaration identities, not names, rewrite 518 references across nine translation-unit/header files. Types, arrays, independent lane state, mutex and scope restoration remain. An ELF initial-exec 8-byte TLS slot removes dynamic TLS resolver calls for the context; portable compiler fallback uses ordinary thread-local storage. Linux x86-64 artifact is not an MT5 EA. No duplicate actual/corrective state is collapsed where an independent decision is needed.
- V11 single event prepares signed basis, trajectory, hash and all independent frozen ridge, grammar, R46 and meta heads in one C++ boundary. It resolves the pinned NumPy 2.5.5 float32 tanh loop and its exact ILP64 CBLAS once, preserving CPU-specific arithmetic and seeded hash. The NumPy capsule and BLAS library stay alive. Bootstrap rejects a mismatched dtype/stride/API/CPU rather than silently using approximate math. Native static packets match an independent 10,000-case reference byte for byte, including quantized, sparse, near-zero and saturated geometry. Non-Linux/other NumPy builds need their own qualification.
- Separate source and owner research binaries send exactly the already-authorized maturity events to an external FIFO. No callbacks into the learner, no file archive, no retained retrospective runtime query surface. Gather-write transport avoids one write syscall per field; failure of external reader is fatal to the research replay, not silent loss. The normal trading artifacts contain no training pipe. Only explicit --training-stream switches to the separate artifacts and validated external consumer.
- One Actual settlement packet carries only genuine realized side, units, cash, issued/filled/settled times, available broad and source feature snapshots plus masks. Virtual profit and destructive loss remain separate directional labels in a common packet carrying one frozen feature snapshot; no Actual outcome invented from virtual results. V17 primary and later counterfactual phases are distinct, V18–V21 preserve each native feature/target width and branch eligibility. V17's inherited >125s research counterfactual is not a trade-ledger record; its existing retention remains in full-pretraining only, with no new historical lookup. Source-only Actual records have an explicit absent-broad flag.
- A separate native external latency teacher progresses four delayed-exit frontiers (next physical quote, 250ms, 1000ms, and additional 2000ms stress) once per received quote. Two fixed 1,200-slot extrema trees yield original 15–30s robust BUY/SELL executable targets and the four-delay stress targets without per-opportunity historical quote scans. External reader never advances beyond the received ordinal. Expired/missing paths are censored, not reconstructed. The learner is not yet fitted. The actual and virtual transport exposes an iterable typed packet source for future specialist-specific training, not a general-purpose classifier.

## Reproduce
Use the protected runtime, pinned Python dependencies (including CPU Torch), a fresh isolated build directory and libclang 19 + Python clang 19.1.7 (build-only dependency). Build from an unpacked parent with the source patch or use the hash-pinned archive. The script only writes to the new build directory and candidate bundle.

    python lineage/context_owner/build_all.py /protected/triple_ledger_cumulative /fresh/build
    python lineage/context_owner/test_v11_event.py /unpacked/parent /protected/triple_ledger_cumulative
    python lineage/mature_training/test_teacher.py /protected/tl_range05_scratch/raw/month09.bin 5015135 90000
    TL_OWNER_PHASE_PROFILE=1 TL_UPSTREAM_PROFILE=1 python restore_and_run.py --runtime /protected/triple_ledger_cumulative --work /fresh/replay --n 450000 --tag control
    python restore_and_run.py --runtime /protected/triple_ledger_cumulative --work /fresh/training --n 90000 --tag train --operational-witness --training-stream

The external receipt validates causal order, packet schemas, independent outcomes, duplicate identities, model-family provenance and latency teachers. It stores aggregate digests/counts only. There is no saved training dataset, no fit, and no live trading.

## Scope and unresolved gates
- 450,000 authentic September quotes, exact finite research/serving lineage unchanged, and overlapping 90,000-quote operational witness. The final long run is 6,923.69 QPS (control 6,582.88); all 46 aggregate checks match. The initial direct context trial did not improve long-run throughput; revised TLS eliminated its avoidable dynamic resolver. Final 90k research transport matches all 60 trading/witness checks; training transport still costs throughput. Whole-system 30k/300k goals remain open. The 450k economic outcome ($500 -> $7.13) is an inherited failure, not a speed-redesign improvement. No promotion.
- V17–V21 are development specialists without an authenticated order consumer; do not silently remove them or pretend they already trade. Advance causal training and held-out authorization after performance and target verification.
- Long-run remaining high costs: V6–V10, V16–V21; broad prediction, native execution and unallocated source-to-owner overhead. Direct full context is now shared, but independent state transitions still occur when required. Need further source-owned clock and market feature scheduling; no more duplicate feature or historical scans.
- One-hour compact specialist market/adaptive context and inherited >125s V17 research counterfactual differ from the strict actual trade-ledger 120s/1,200-quote cap. No arbitrary resets. The prior source's one-hour implementation uses bucketed expiry and is not a claim of exact hard one-hour influence for all specialists. Full-population, sustained memory and high-volume end-to-end tests, causal held-out fit/profit validation, and single-MT5 implementation remain necessary.

See receipts/context_native_training_receipt.json for run measurements and comparison counts.

## Verified checkpoint artifacts
Full binary checkpoint: https://drive.google.com/file/d/15qGl-YQ3D4bURWFBB43XhZXeBHWanAuK/view
SHA-256 (Drive checksum verified): 672daaddc67bd36ab0956187f347e5a304ff824b3fb7cb6d12a7d53c85a0ecbf
Parent binary checkpoint: https://drive.google.com/file/d/1Egd7rf0m6m2CBoEkIRWc6gunaWcxuezO/view
Parent SHA-256: 3744e26888645256e9abcf0643ade803c42498f44eb8237c45b17b2cc491c15c
Apply source_changes.patch to the unpacked parent, not main. Rebuild and seal using the isolated wrapper; use the archived binary for the exact measured artifacts. No raw tick data or trade history is included.

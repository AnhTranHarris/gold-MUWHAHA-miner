# WU28 — additive lifecycle-state recovery
Parent: WU27 component recovery, commit 74f4ba4509599b81b9c7683f541ddfcf8a93b8b8.

The WU28 opt-in build retains all existing WU27 functions and execution modes. It adds a separate canonical wire schema for HFT07 Hold BUY/SELL actual and corrective books, unresolved Hold contracts, trailing actual/corrective/regret learners, reliability clocks, policy-lifecycle learner, pending/observed trailing episodes, early-exit/profit-exit shadow and feedback records, cliff/protection shadow and feedback records, and protection/account attempt state. Only active or open-position-referenced shadow slots are serialized; finished historical reporting rows stay in the existing runtime. Frozen asset pointers are not serialized or replaced. The import must be bound to a matching native quote frontier and configuration; scope and payload digests are checked by the Python checkpoint driver.

Build (requires the WU27 source and asset chain):
```sh
python work/lifecycle_population/warm_lifecycle/build_lifecycle_state.py
TL_COMPONENT_AT=5075 TL_LIFECYCLE_AT=5075,7874 bash recovery/run_wu28_lifecycle_candidate.sh --received-tape "$PWD/recovery/wu26_received_may10k.bin" --engineering-prefix 10000 --out "$PWD/work/lifecycle_population/warm_lifecycle/wu28_may10k"
```

QC: run recovery/wu27_qc.py against WU26 May control and recovery/wu28_qc.py against WU27 May control with the WU28 binary, using PYTHONPATH=work/lifecycle_population and the existing native library path. Both passed. The two WU28 payloads decoded in a fresh process with no quote tape and restored live state in the running native engine. Stale frontier, truncation, corrupted magic, wrong scope and altered digest rejected. No fitting, new directional policy, new masking or entry authority changes. The 10k engineering fixture contains nonempty Hold/trailing learners but zero active exit/cliff/protection shadow slots at both restoration frontiers. These latter paths are implemented, not yet qualified with populated contracts. The remaining opaque native evidence/AOVL inference state and Python specialist recovery are not covered by this delta. This is not an independent full-process restart, broker recovery or profit qualification. The last qualified runtime remains available.

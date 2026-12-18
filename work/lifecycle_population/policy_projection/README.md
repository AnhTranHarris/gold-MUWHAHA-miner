# Triple Ledger source-policy streaming and projection (engineering candidate)

Parent: e49862c201b2facc839193640c7e63cfc17bce21. Preserve the complete inherited
entry, hold, profit exit, early exit, trailing stop and account-survivability
path. No model, specialist, BUY/SELL equation, threshold, lifecycle or book
window is intentionally changed. This work is computation-only, not training,
profit optimization or an authorization to trade live.

## Implementation

- V6: direct incremental state for 9 original basic and 7 original stream
  policies. The original research-mode setting is preserved, not toggled.
- V7: direct incremental state for 12 policies in each of the two original
  source modes. State carries across source bundles as in the original replay;
  pending outcomes and scheduling slots restart at the original boundary.
- V8: existing parent delta retained.
- V9/V10/V11: reuse source ABI row/parent/stat/path projections instead of
  rematerializing historical fields each call. Label release is chronological;
  last-fill and just-matured values remain speculative, and are rolled back
  after invocation. V11 native/event union preserves both independent streams.
- Source matrices are not trade ledgers. They contain compact original input
  columns for the active and adjacent source bundle; their source-bundle size
  may grow. Existing spool allocator is retained. This does not redefine the
  operational 120-second ledgers or remove their inherited constraints.
- V9–V11 original policy routines and later-month internal matrix inference are
  unchanged. This is not a claim of constant-time end-to-end inference.

## Reproduction

Using the recovered lifecycle project and original runtime assets, from
`work/lifecycle_population`:

```sh
python policy_projection/build_candidate.py
TL_PROJECTION_PARITY=1 TL_V67_DELTA_PARITY=1 TL_V8_DELTA_PARITY=1 TL_SOURCE_TRACE=1 \
  bash policy_projection/launch.sh january /absolute/new/qc30k --prefix 30000
bash policy_delta/launch.sh january /absolute/new/qc_parent100k --prefix 100000
bash policy_projection/launch.sh january /absolute/new/qc_candidate100k --prefix 100000
```

No external trade opportunities or duplicate tick database is required.
Use the canonical Coinexx real-tick input. The engineering launcher rejects
protected-month execution until separately qualified. The original runtime
source is untouched, and the preceding candidate remains available for rollback.
See qualification.json for measured results and limitations.

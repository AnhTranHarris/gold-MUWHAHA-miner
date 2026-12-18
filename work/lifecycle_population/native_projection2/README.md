# Triple Ledger received-record blocks and R4 machine-code cache — 2026-12-18

Engineering candidate only, based on the approved V5/V7 build at
`0b89722b7452b6c499f5a9fb5fc5a83253463f82`. The previous recovery archive and
V5/V7 delta were restored and verified by SHA-256 after a host reset. The
original runtime, tape, all specialist call paths, ledger authority, BUY/SELL
separation, 120-second operational ledger, and lifecycle configuration remain
unchanged. This is neither directional retraining nor a walk-forward/demo claim.

## Changes tested

- **Native V19/V20/V21 source-policy record transport:** construct each original
  record directly into a reserved block, instead of building a stack record,
  copying it into a vector, and relocating previous full-width records when the
  vector grows. Existing ordinals and publication timing are preserved.
  V19 also reuses the first 64 quote-local geometry fields at the same decision
  quote; the eight origin-specific fields and every callback remain distinct.
  These are existing receiver/source records, not additional ledger history.
  No original record retention is extended by this patch.
- **R4 startup:** materialize the existing approved AST transformer as an
  importable Python module, changing only the Numba cache flag. The original
  adaptive Memory owner, input arrays, arithmetic, model state, and maturity
  rules remain intact. Only compiled object code is cached. The startup
  profiler identified nine JIT calls (14.35 s inclusive in a profiled run), of
  which the existing R4 callback was 7.35 s; profiler times were measured
  while a C++ compile was running and are not clean benchmark timings.
  Generated source and parent transform are pinned. Native Numba cache
  compatibility is CPU, Python and toolchain dependent. A cache miss compiles
  normally; this is not a serialized trained model or a prediction cache.

## Reproduction

Restore the original runtime, recovery and V5/V7 delta. Use the pinned
versions in provenance.json and original tape references. From this directory:

```bash
python build_candidate.py
g++ -std=c++17 -O2 test_record_blocks.cpp -o /tmp/tl_record_blocks
/tmp/tl_record_blocks
python build_r4_cache.py
TL_V5V7_CANDIDATE=1 TL_SOURCE_TRACE=1 TL_V5V7_TIMING=1 \
  bash launch.sh january "$PWD/restored_reference" --prefix 30000
TL_V5V7_CANDIDATE=1 TL_RECORD_BLOCKS=1 TL_SOURCE_TRACE=1 TL_V5V7_TIMING=1 \
  bash launch.sh january "$PWD/record_trace" --prefix 30000
TL_V5V7_CANDIDATE=1 TL_RECORD_BLOCKS=1 TL_R4_CODE_CACHE=1 TL_SOURCE_TRACE=1 TL_V5V7_TIMING=1 \
  bash launch.sh january "$PWD/cache_cold_trace" --prefix 30000
python benchmark.py
python test_r4_cache.py
python benchmark_cache_only.py
python qualify.py
```

Fresh output directories are required. The random window is from the original
Jan Coinexx tape, zero-based start 3,292,073, 30,000 chronologically ordered
quotes; seed 20261218. Source trace comparison excludes wall time, includes all
callback counts and byte digests. Trade journal and stable receipt equality
are checked independently. Only the approved V5/V7 parent remains operational
until an acceleration is qualified. An opt-in candidate_launch.sh exists to
enable both experimental changes under the inherited January-only guard.
No raw tape duplicated.

## Measured result and disposition

The restored parent exactly matched the prior saved 85,007 callback digests
and trade journal. Record-block-only, cold combined, warm cache-only traced
replays each matched all 85,007 callback digests, stable receipts, and all
trade bytes. All six uninstrumented timing runs also matched the stable
receipt and trades. Independent block test verified 10,001 construction,
publication, pointer stability, boundary and copy cases. Isolated R4 test:
360 chronological prefixes and 301 matured rows, exact states and outputs;
5.055 s original cold compile+work versus 0.01254 s warm compiled cache+work
(cache hit 1, miss 0). This is not a whole-engine speed measurement.

| Configuration | Sustained wall quotes/s | Process CPU quotes/s | Mean whole launch |
|---|---:|---:|---:|
| Approved V5/V7 | 1,895.13 | 1,900.65 | 34.361 s |
| Record blocks + R4 cache | 1,836.59 | 1,840.14 | 34.159 s |
| R4 code cache only | 1,612.43 | 1,616.47 | 36.969 s |

Parent / combined were serial A/B/B/A (each measured on last 28,975 quotes).
Cache-only runs were subsequent, not interleaved, so the slowdown cannot be
assigned solely to this modification. CPU/wall was 99.7–99.8%, with no evidence
host waiting explains these measured runs. The combined candidate was 3.09%
slower sustained, with a negligible +0.59% launch improvement; no promotion.
R4 first-call savings were not reproduced as a material end-to-end gain.
**Neither candidate is approved.** Retain the prior V5/V7 launcher, engine,
and exact parent lineage. No changes to normal launch paths. No trade
performance or protected-fold claims. Next useful target is the current
approved engine's sustained callback dispatch/array-packing profile, rather
than reducing startup time or removing received specialist paths.

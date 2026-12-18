import json,pathlib
W=pathlib.Path('work/lifecycle_population/warm_lifecycle')
q=json.loads((W/'QC_20261218_WU16.json').read_text());runs=q['runs']
f=q['native_fixture'];active=[r for r in f['folds'] if r['active_source']];old=sum(r['original_s'] for r in active);new=sum(r['resident_s'] for r in active)
lines=['# WU16 — resident H06R4R source and zero-copy original native projection','',
'Parent: WU14. WU15 retained as optional, not promoted. No model fitting, policy removal, new trade authority, quantization, or modification of original BUY/SELL, Actual / Maximum Profit / Maximum Loss domains. Original source reference remains its own provenance; no new future quote access. Operational 120-second ledger bounds remain unchanged.','',
'## Measured bottlenecks','',
'Fresh protected WU14 30,000 August quote tail profile: 27,637,636 calls / 52.364 instrumented seconds. Original H06R4R native_trace: 566 requests, 3,396 repeated NPZ member decompressions. The original active-source C++ wrapper also constructs a vector of the entire received quote prefix for each projection and its independent prefix witness. This is unbounded copy work with respect to session age.','',
'## WU16A: approved resident source/feature cooperation','',
'- Reuse the already-loaded, SHA-validated TraceSource.z; do not allocate a second monthly trace or cache any new market rows. Match source month and existing causal trace membership. The original side-specific native trace assertion adaptation and entire arithmetic remain unchanged.',
'- Load only the eight required frozen projection/policy head members once per source-owner and decision month (two files, read-only weights). No cache crosses an owner or month. No model weights are changed.',
'- Prepare each original feature packet once per evaluation; reuse it for that same policy product and its immutable research message. Economic, race, ledger_race and trace_race retain distinct weights, gates, requests, role, recipient and origin. No arithmetic regrouping.',
'- Direct diagnostic: all 566 original observed outputs byte-exact, 2,264 duplicate feature preparation requests avoided; three of four modes allocate stacks (1,698 redundant stack constructions). Full replay 267 offers, 41 trades, 17 native arrays, 1,660 menu fields, 85 early fields, 87,015 research evidence records, 870 shared lane packets, 3,685 account-path records, same lifecycle and canonical HFT receipts.','',
'## WU16B: approved zero-copy C++ read-only view','',
'- Build from SHA-pinned original V16 scan.cpp (7f5c70ea21d180440d401f3c08ad09ad6d9f8370fa3c6c3551556ae7af606ab5). Change only feature input view from const vector to checked const pointer view; retain all 140 arithmetic outputs and original 8 windows, independent prefix witness and output indexing. No tape pointer retained. Reject invalid ordinals before computation; unsupported layout uses original path.',
'- Native fixture: 90 real-prefix trace cases, all nine decision months, both sides, original active and fallback paths. 40 direct native projector calls compared exactly (16,800 coordinates), plus complete trace comparisons. Active fold isolated trace wall time %.6fs -> %.6fs (%.1fx). Diagnostic projection copies included in reported counters; the optimized trace path itself avoids 314,834,292 records / 5,037,348,672 bytes of logical quote copying over 40 active trace cases. Not a complete bot throughput claim.'%(old,new,old/new),'',
'## Protected engineering replay','',
'| Run | Month | Whole quotes/sec | Tail quotes/sec | exact |','|---|---:|---:|---:|---|']
for k,v in runs.items():lines.append('| %s | %d | %.2f | %.2f | %s |'%(k,v['month'],v['whole_qps'],v['tail_qps'],v['exact_parity']))
lines+=['','WU16A strict two-candidate/both-control whole and tail speed gate: **%s**.'%q['approved_resident_archive'],
'WU16B strict active-month repeated whole and tail speed gate: **%s**. Native promotion requires both exact active candidates to exceed both fresh controls.'%q['active_repeat_speed_gate'],
'The fixed engineering samples and source fixtures are not nine-month trading performance, training, live demo verification or evidence of future profitability. All quote inputs are chronological and original. Different host runs cannot be compared to historic throughput without a matching control.','',
'## Reproduction','',
'bash recovery/run_approved_wu16.sh --month 8 --engineering-prefix 30000 --out <new-dir> selects the qualified WU16 configuration recorded in the QC document. WU16B is separately selectable using TL_RESIDENT_HOLD=1 TL_RESIDENT_HOLD_NATIVE=1 with recovery/wu16_active_bench.sh or the matching full protected flags. Rollback with WU14 (clear both resident flags).',
'Build native projection using python work/lifecycle_population/warm_lifecycle/build_resident_projection.py; fixture using OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 python work/lifecycle_population/warm_lifecycle/test_resident_hold.py --native.','',
'The consolidated Drive restore overlay carries all final pinned archive members; assumes the existing base source/tape workspace and package versions, excludes raw monthly quote tapes.']
(W/'README_WU16.md').write_text('\n'.join(lines)+'\n')

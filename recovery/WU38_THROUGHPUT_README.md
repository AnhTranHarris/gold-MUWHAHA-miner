# WU38 throughput candidate (not target-qualified)
Preserve WU37. Full April 45,000 quote replay, same received tape, 1 position,
0.01 lot and current protected full entry/downstream logic. Same benchmark
mode excludes repeated recovery checkpoint certification, not observers or
reports. No fit, weight, ledger, specialist, exit or numerical-rounding change.

- Control: 504.26 warm / 392.76 whole quotes/sec.
- Thread cap only: 513.10 warm / 393.09 whole quotes/sec; 106.15 CPU user seconds versus 325.17.
- Thread cap + tagged Zstandard level 3 lossless reporting: 544.27 warm / 416.47 whole quotes/sec; 108.052 sec complete wall; 100.866 CPU user sec.
- All 17 native arrays, trades, downstream receipts and individual native journals exact;
  495,973 evidence/payload/research rows plus 279 durable frontiers exact.
  Candidate report SQLite 91,000,832 bytes vs 89,407,488 control. No copy of tick data.
  Candidate is separately runnable; report format reader keeps old zlib support.
  Dependency: zstandard 0.25.0 as tested. Absent library fails rather than silently changing configuration.
- 2,000 quotes/sec target NOT met. Do not initiate nine-month population or label this ready.
  Need a substantive architectural acceleration: profile same full-runtime path;
  decouple proof/report serialization from order-dependency execution without
  removing any trading computation; use bounded native packets and parallel
  independent original specialist workers only where causal data dependencies permit.
  Keep complete protected execution results and separate measured reporting throughput.

Reproduce with the WU37 parent files and original 45k received tape, same
TL_WU37_BENCHMARK and TL_WU35_PARENT settings. Use
recovery/run_wu38_speed_candidate.sh instead of run_wu37_upstream.sh.
QC: python recovery/wu38_speed_qc.py wu37_benchmark45k wu38_zstd45k.

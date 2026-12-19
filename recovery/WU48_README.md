# WU48 — native V12–V14 source packets, rejected
Protected default: WU44. This isolated research candidate moves all separate
BUY/SELL and scheduling-domain V12, V13 and V14 frozen head products and scores
to C++ using the exact NumPy OpenBLAS ABI and original tanh ufunc. The original
V12 basis and already-qualified native V13/V14 geometry remain. This is not a
new model or an independent trading path. Frozen head pointers are held for
the model lifetime; an adaptive/rebinding model owner would need an explicit
model-generation invalidation contract before reuse in such an owner.

2,304 fixture comparisons over modeled months 2–9 are byte-exact. Full
45,000 April-quote chronological run: 1059 offers, 122 entries, 121 settlements.
All native arrays (17), trade journal, matured and observer receipts, H06
journals, research report rows and observer/grid JSONL witnesses are exact.

Warm QPS: 581.79 protected vs 521.29 candidate.
End-to-end: 427.69 protected vs 386.73 candidate.
The candidate is rejected. No default change, no new fit, no ledger window
relaxation. The 2,000 QPS recovery target remains unachieved.

Full runtime CPU sampler: 21,521 instruction samples; Python 9,002, NumPy
5,290, engine 890, libc 2,837. Module-level sampling is diagnostic, not an
exact attribution of wall time or evidence of performance gain. Combined
Python/NumPy share 66.41%. WU47 timing independently identified prefill as
70% of native stage time. Whole-route cross-language execution is the target.
Do not repeat isolated V12–V14 native scoring as a speed solution. A complete
foreground native source-event executor including state advancement, geometry,
independent heads, causal maturity, and publication is the next architectural
target. Preserve all trading decisions and measured causal behavior; separately
schedule non-authoritative research export without dropping evidence.

Rebuild: run recovery/build_wu48.sh. Opt-in flags (separately):
TL_WU48_SAMPLE=1 or TL_WU48_NATIVE_PACKET=1 on the WU44 runner.
Use same tape, same full workload and parent checkpoint. Fixture:
OPENBLAS_NUM_THREADS=1 PYTHONPATH=work/runtime/triple_ledger_cumulative:work/lifecycle_population python recovery/wu48_source_fixture.py

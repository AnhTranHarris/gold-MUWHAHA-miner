# WU47: critical path and grouped head dispatch (not promoted)

WU44 remains the protected default. The measured 30,000-quote native timing
identified prefill opportunity generation and source advancement as 29.920 s
of 42.789 s combined native stage time (70%). Independent corrective execution
was negligible. This is a diagnostic prefix, not a training sample or a full
population result. Two earlier attempts finished quote processing but the
diagnostic exporter was placed outside the lifetime of the native handles;
the corrected exporter runs before finalization.

The opt-in candidate eliminates empty group inference and shares V16 geometry
only within a single event, preserving independent directional weights and
nonempty computations. On identical 45,000 April quotes it eliminated 268,648
head/geometry evaluations; all 17 native arrays, trade journal, all downstream
receipts, research spool rows, H06 journals and observer/grid witnesses matched.
Warm throughput fell from 581.79 to 560.85 quotes/s; the candidate is rejected.
No new fit, training, model authority, ledger window, or default route change.

Do not repeat this candidate as a speed solution. The source/pre-entry graph is
the critical-path target: pursue native event packet execution (including V11–
V21 source geometry, empirical model inference and publication) rather than
counting skipped calls in isolation. 2,000 quotes/s is not yet demonstrated.
Rebuild diagnostic engine with build_wu47_profile.py on the existing WU40
generated native source. Run diagnostic with TL_WU40_NATIVE_PROFILE=1,
candidate with TL_WU47_GROUP_ROUTE=1, both on the same protected runner.

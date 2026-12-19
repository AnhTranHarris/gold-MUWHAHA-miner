# WU36 — cooperative original-specialist continuation and bounded report ingestion

Parent Git commit: 42927cfed79effef53ae561ac70020b716094f58 (WU35); parent Drive delta: 1KhRosHmSNL0m4Ea6SUk3LHCq1N01rwmK. This is an engineering candidate. No trading model weights, authority, thresholds, direction routing, execution constraints or inherited specialist logic are intentionally altered.

- The independent native continuation now calls the original complete H06R4U/V/W chain, including book-specific maturity and memory, and the 4N hypotheses, 4B hazard/4D surface, and 4E atlas. The actual runtime already ran these; the change is their independent stateful reattachment after a restart. Existing R99 and R61 received-only packets are supplied as causal upstream facts (not recorded 4U/V/W predictions). Forecasts, choices, resolutions and matured memory are compared after computation.
- Reattach the existing 4B incremental grid accumulator from WU32. Rebuilding it from bounded raw quotes alone changed floating-point coordinates; the exact serialized accumulator preserves the original output rather than rounding or tolerating differences. Independent continuations compare every subsequent specialist packet to the integrated parent, with the original physically truncated scanner check retained in normal integrated execution.
- State handoff contains active contract observations and request resolutions, active hazard identity keys and aggregate memory at the inherited horizons. Raw quote context is separately bounded; the original 30-minute aggregate specialist memory is not unrestricted historical trade records. Learned native bank restoration is deliberately rejected if attached banks are nonempty and lack a typed binding. This qualification does not fit models or authorize new decisions.
- Replace whole native report-array copies for 4D, 4E, 4F and 4F path journals with 4,096-record range transfers. SQLite backed ordered key/row lookups preserve original report consumers and original numerical verification; no quote-time strategy intelligence is merged. SQLite disk capacity remains necessary; other Python diagnostic dictionaries still exist. The report receipt's disk_bytes is the main DB size at receipt time (not WAL-inclusive); independent QC measures the main file after closure.
- This is not full autonomous restoration, a new throughput benchmark, or live/demo deployment. The independent worker still receives executed fills/settlements and source R99/R61 projection packets; 4R/4T remain acknowledgement callbacks in this isolated worker only. Ordinary integrated execution uses the inherited handlers. Source-only overlay does not duplicate the raw Coinexx tape.

## Reproduction
From the WU35 source and dependency root, rebuild using:
    python work/lifecycle_population/warm_lifecycle/build_cooperative_recovery.py

Use the pinned received engineering prefixes and WU35 controls:
    TL_WU35_PARENT=/path/to/wu34_may10k TL_COMPONENT_AT=5075 TL_LIFECYCLE_AT=5075 TL_DOWNSTREAM_AT=5075,7874 TL_WU31_RETEST_PARENT=0 bash recovery/run_wu36_cooperative.sh --received-tape /path/to/may10k.bin --engineering-prefix 10000 --out /path/to/wu36_may10k
    TL_WU35_PARENT=/path/to/wu34_april45k TL_COMPONENT_AT=41725 TL_LIFECYCLE_AT=41725 TL_DOWNSTREAM_AT=41725,41765 TL_WU31_RETEST_PARENT=0 bash recovery/run_wu36_cooperative.sh --received-tape /path/to/april45k.bin --engineering-prefix 45000 --out /path/to/wu36_april45k
    python recovery/wu36_native_qc.py /path/to/wu36_may10k /path/to/may10k.bin
    python recovery/wu36_native_qc.py /path/to/wu36_april45k /path/to/april45k.bin
    python recovery/wu36_report_qc.py /path/to/wu36_may10k
    python recovery/wu36_report_qc.py /path/to/wu36_april45k
Source files are checksum-pinned in WU36_SOURCE_MANIFEST.json. No additional raw tick population is uploaded.

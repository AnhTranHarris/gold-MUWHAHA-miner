# Protected original-fold acceleration and sustained native control
2026-12-17 — engineering QC, not forecast training or monthly profit grading.

Build after restoring approved code/model artifacts and the original nine
Coinexx tapes. Git contains source only.
```bash
python work/lifecycle_population/prepare_workspace.py
python work/lifecycle_population/build_protected.py
bash work/lifecycle_population/speed/build.sh
bash work/lifecycle_population/speed3/build.sh
bash work/lifecycle_population/speed4/build.sh
python work/lifecycle_population/speed4/test_exact.py
```
`TL_EXACT_SPEED=4` on the original protected-month runner enables the
existing level-3 exact compute changes and two additional optimizations:
* V9 checks the full original static and matured prefix without repeatedly
  reconstructing its entire mixed-dtype historical matrix. Its existing
  recompute-on-change and original memory state are unchanged.
* Native H06R4D computes shared one-event horizon/latency economics once
  per mode, then evaluates every original/shadow threshold and five roles
  with the original masks. No new trade authority, thresholds, labels,
  or forecasts. Unsupported or nonfinite input falls back to the original.
  `TL_SURFACE_PARITY=1` enables per-call differential checking.

August 33,793-quote protected-engine QC: 64 settled trades, 65 admitted,
354 offers, unchanged receipt fields except elapsed time, exact CSV match.
February 16,385-quote engineering prefix: unchanged reference receipt;
no settled trades within that prefix. The scope is **end-to-end engineering
tested in February/August only**; the one-event 4D kernel was differentially
tested with original frozen model banks from February–September.
The protected runner keeps original per-month initialization; chronological
adaptive state continuity across calendar model-fold boundaries is not
implemented. No complete month or nine-month performance is inferred.

## Full January run
```bash
TL_EXACT_SPEED=3 work/lifecycle_population/run_coinexx_january.sh /path/to/new-full-January
```
Do not pass an engineering prefix for the full population. Output includes
small fsynced settlement journal, progress, restart scope, and run control.
No copying of source tick dataset.

## Same-process pause / resume
Create the file `PAUSE` in the active output folder. After the next
committed native block, `control.json` reports `paused`, with the same
run ID and received frontier. Removing that file resumes the **same**
native replay process, including all adaptive memory and open positions.
The control mode does not serialize or copy the heap. `STOP` requests a
cooperative stop; it does not invent an exit or restart a learner.
If the host terminates the process, exact reconstruction still requires
chronological replay. Where scope matches, `--verify-restart-from OLD_OUTPUT`
checks the old committed settlement prefix and frontier against a new
output directory. Do not confuse this witness with heap restoration.
A process status is meaningful only while the host actually remains alive.
The existing month-fold campaign driver is an explicitly independent-fold
baseline, not the continuous native learner promised for later deployment.

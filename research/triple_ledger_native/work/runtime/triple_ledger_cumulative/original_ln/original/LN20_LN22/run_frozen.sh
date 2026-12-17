#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
for m in "$@"; do
 if [[ -f result${m}.csv ]]; then continue; fi
 ./micro "${LEDGER_DATA:-/mnt/data}/XAUUSD_MT5_BROKER_2026_${m}_ticks_ALL.csv.gz" score control_aux.txt micro_control.txt micro_supervised.txt >score${m}.bin.tmp 2>score${m}.log
 mv score${m}.bin.tmp score${m}.bin
 python grade_aux.py "$((10#$m))" control_aux micro_control micro_supervised >grade${m}.log
 # Score files can be deleted after verification; preserve for final forensic matching until then.
done

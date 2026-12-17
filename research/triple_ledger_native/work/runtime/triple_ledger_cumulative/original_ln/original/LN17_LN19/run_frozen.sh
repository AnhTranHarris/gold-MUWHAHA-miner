#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
export LEDGER_DATA="${LEDGER_DATA:-/mnt/data}"
for m in 06 07 08 09; do
 ./kernel "$LEDGER_DATA"/XAUUSD_MT5_BROKER_2026_${m}_ticks_ALL.csv.gz score neutral.txt event_kernel.txt > frozen${m}.bin 2> frozen${m}.log
 python frozen.py "$((10#$m))" > frozen_grade${m}.log
 rm frozen${m}.bin
done
touch frozen_done

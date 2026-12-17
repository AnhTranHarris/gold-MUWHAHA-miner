#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
export LEDGER_DATA="${LEDGER_DATA:-/mnt/data}"
for m in 06 07 08 09; do
 ./graph "$LEDGER_DATA/XAUUSD_MT5_BROKER_2026_${m}_ticks_ALL.csv.gz" score additive.txt graph.txt > gscore${m}.bin 2> gscore${m}.log
 python grade_graph.py "$((10#$m))" > graph_grade${m}.log
 rm gscore${m}.bin
done
touch graph_frozen_done

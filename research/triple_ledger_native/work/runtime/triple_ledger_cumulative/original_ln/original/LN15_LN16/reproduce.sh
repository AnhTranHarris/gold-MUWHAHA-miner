#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
export LEDGER_DATA="${LEDGER_DATA:-/mnt/data}"
python prepare.py
g++ -O3 -std=c++17 -fopenmp scanner.cpp -lz -o scan
g++ -O3 -std=c++17 -fopenmp grid.cpp -lz -o grid
g++ -O3 -std=c++17 parity.cpp -o parity
for m in 01 02 03 04; do
 ./scan "$LEDGER_DATA/XAUUSD_MT5_BROKER_2026_${m}_ticks_ALL.csv.gz" train target_${m}.txt > train${m}.bin
 ./grid "$LEDGER_DATA/XAUUSD_MT5_BROKER_2026_${m}_ticks_ALL.csv.gz" train target_${m}.txt > gridtrain${m}.bin
done
# Frozen models supplied; fitting scripts retained. Refit only when explicitly required.
for m in 05 06 07 08 09; do
 ./scan "$LEDGER_DATA/XAUUSD_MT5_BROKER_2026_${m}_ticks_ALL.csv.gz" score direct.txt arrival.txt direction.txt formation.txt barrier.txt > score${m}.bin
 python grade.py "$((10#$m))"
 ./grid "$LEDGER_DATA/XAUUSD_MT5_BROKER_2026_${m}_ticks_ALL.csv.gz" score rolling_control.txt fib_grid.txt lattice.txt lattice_only.txt > gridscore${m}.bin
 python grid_grade.py "$((10#$m))"
done
python qa.py

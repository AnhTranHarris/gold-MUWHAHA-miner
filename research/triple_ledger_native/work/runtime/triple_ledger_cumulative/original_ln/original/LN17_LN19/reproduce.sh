#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export LEDGER_DATA="${LEDGER_DATA:-/mnt/data}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
python prepare.py
g++ -O3 -std=c++17 -fopenmp sync.cpp -lz -o sync
g++ -O3 -std=c++17 -fopenmp kernel.cpp -lz -o kernel
g++ -O3 -march=native -std=c++17 -fopenmp graph.cpp -lz -o graph
g++ -O3 -std=c++17 parity.cpp -o parity
g++ -O3 -march=native -std=c++17 -fopenmp graph_parity.cpp -o graph_parity
g++ -O2 -std=c++17 -fopenmp reset_test.cpp -lz -o reset_test
./reset_test
python fixture_check.py
# Use frozen trained exports. To retrain, regenerate train/ktrain rows then use the provided fit scripts.
# May screening (does not change frozen settings unless called explicitly):
if [[ "${RECALIBRATE:-0}" == 1 ]]; then
 ./sync "$LEDGER_DATA/XAUUSD_MT5_BROKER_2026_05_ticks_ALL.csv.gz" score prior.txt neutral.txt fibonacci.txt uniform.txt > gridscore05.bin
 python grade.py 5
 ./kernel "$LEDGER_DATA/XAUUSD_MT5_BROKER_2026_05_ticks_ALL.csv.gz" score event_kernel.txt kernel_only.txt > kscore05.bin
 python grade_kernel.py 5
 ./graph "$LEDGER_DATA/XAUUSD_MT5_BROKER_2026_05_ticks_ALL.csv.gz" score additive.txt graph.txt > gscore05.bin
 python grade_graph.py 5
fi
bash run_frozen.sh
bash run_graph.sh
python qa.py

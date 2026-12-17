#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export LEDGER_DATA="${LEDGER_DATA:-/mnt/data}" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3
python prior/prepare.py
g++ -O3 -march=native -fopenmp -std=c++17 traj.cpp -lz -o traj
g++ -O3 -march=native -fopenmp -DFIXTURE -std=c++17 traj.cpp -lz -o fixture
if [[ "${REFIT:-0}" == 1 ]]; then
 for m in 01 02 03 04 05; do ./traj "$LEDGER_DATA/XAUUSD_MT5_BROKER_2026_${m}_ticks_ALL.csv.gz" train "prior/target_${m}.txt" >"train${m}.bin" 2>"train${m}.log"; done
 for name in control proto contrast teacher hard aligned elastic; do python fit.py "$name" >"$name.log"; done
fi
./traj "$LEDGER_DATA/XAUUSD_MT5_BROKER_2026_05_ticks_ALL.csv.gz" score control.txt proto.txt contrast.txt hard.txt >score05.bin
./traj "$LEDGER_DATA/XAUUSD_MT5_BROKER_2026_05_ticks_ALL.csv.gz" score aligned.txt elastic.txt >score05elastic.bin
python grade.py 5 control,proto,contrast,hard
python grade.py 5 aligned,elastic elastic
# Only REFIT regenerates context coefficients and May settings; otherwise use archived settings.
if [[ "${REFIT:-0}" == 1 ]]; then python context.py 5; fi
for m in 06 07 08 09; do
 ./traj "$LEDGER_DATA/XAUUSD_MT5_BROKER_2026_${m}_ticks_ALL.csv.gz" score proto.txt >"score${m}.bin" 2>"score${m}.log"
 python context.py "$((10#$m))"
done
python audit.py
python qa.py

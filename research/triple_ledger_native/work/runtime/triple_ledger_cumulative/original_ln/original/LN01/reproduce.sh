#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export LEDGER_DATA="${LEDGER_DATA:-/mnt/data}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
for name in scan run portfolio verify; do g++ -O3 -std=c++17 "$name.cpp" -lz -o "$name"; done
python prepare.py
for m in 01 02 03 04; do ./scan "$LEDGER_DATA/XAUUSD_MT5_BROKER_2026_${m}_ticks_ALL.csv.gz" train "target_${m}.txt" > "train_${m}.bin" 2> "train_${m}.log" & done; wait
python fit.py
python fit_exit.py
python verify.py
./verify
./scan "$LEDGER_DATA/XAUUSD_MT5_BROKER_2026_05_ticks_ALL.csv.gz" score entry.txt hold.txt > score_05.bin
python calibrate.py
read -r hi lo < <(python -c 'import json;s=json.load(open("calibration.json"))["selected"];print(s["hi"],s["lo"])')
for m in 01 02 03 04 05 06 07 08 09; do
 ./run "$LEDGER_DATA/XAUUSD_MT5_BROKER_2026_${m}_ticks_ALL.csv.gz" "$hi" "$lo" entry.txt hold.txt favorable.txt adverse.txt > "trades_${m}.csv" 2> "run_${m}.log" &
 if [[ $m == 04 || $m == 08 || $m == 09 ]]; then wait; fi
done
for m in 01 02 03 04 05 06 07 08 09; do
 ./portfolio "$LEDGER_DATA/XAUUSD_MT5_BROKER_2026_${m}_ticks_ALL.csv.gz" "trades_${m}.csv" > "port_${m}.csv" &
 if [[ $m == 04 || $m == 08 || $m == 09 ]]; then wait; fi
done
python grade.py

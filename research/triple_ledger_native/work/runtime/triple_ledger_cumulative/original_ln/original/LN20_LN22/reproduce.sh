#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export LEDGER_DATA="${LEDGER_DATA:-/mnt/data}"
python prepare.py
for exe in aux score3 micro innov parity parity_innov; do g++ -O3 -march=native -fopenmp -std=c++17 "$exe.cpp" -lz -o "$exe"; done
# Frozen exports are supplied; optional REFIT=1 reconstructs training and original fixtures.
if [[ "${REFIT:-0}" == 1 ]]; then
 for m in 01 02 03 04 05; do
  ./aux "$LEDGER_DATA/XAUUSD_MT5_BROKER_2026_${m}_ticks_ALL.csv.gz" train "target_${m}.txt" >"train${m}.bin" 2>"train${m}.log"
  ./micro "$LEDGER_DATA/XAUUSD_MT5_BROKER_2026_${m}_ticks_ALL.csv.gz" train "target_${m}.txt" >"micro${m}.bin" 2>"micro${m}.log"
 done
 python forensic.py; python micro_forensic.py
 for n in control_aux frozen_aux joint_aux; do python fit_aux.py "$n"; done
 python evaluate_aux.py
 for n in micro_control micro_supervised; do python fit_micro.py "$n"; done
 python micro_eval.py
 python fit_forecast.py
 for m in 03 04; do ./innov "$LEDGER_DATA/XAUUSD_MT5_BROKER_2026_${m}_ticks_ALL.csv.gz" train control_aux.txt micro_supervised.txt forecast.txt "target_${m}.txt" >"innov${m}.bin"; done
 for n in forecast_control innovation; do python fit_innov.py "$n"; done
 python parity_innov.py
fi
./score3 "$LEDGER_DATA/XAUUSD_MT5_BROKER_2026_05_ticks_ALL.csv.gz" score control_aux.txt frozen_aux.txt joint_aux.txt >aux_score05.bin
./micro "$LEDGER_DATA/XAUUSD_MT5_BROKER_2026_05_ticks_ALL.csv.gz" score control_aux.txt micro_control.txt micro_supervised.txt >score05.bin
./innov "$LEDGER_DATA/XAUUSD_MT5_BROKER_2026_05_ticks_ALL.csv.gz" score control_aux.txt micro_supervised.txt forecast.txt forecast_control.txt innovation.txt >innov_score05.bin
# Use saved selection settings rather than recalibrating on an evaluation month.
for m in 06 07 08 09; do
 ./micro "$LEDGER_DATA/XAUUSD_MT5_BROKER_2026_${m}_ticks_ALL.csv.gz" score control_aux.txt micro_control.txt micro_supervised.txt >"score${m}.bin"
 python grade_aux.py "$((10#$m))" control_aux micro_control micro_supervised
 done
python full_forensic.py; python frozen_forensic.py; python qa.py; python parity.py

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
# Use the source-pinned quote tape and preserved V16 source-scanner cache.
# No fit or trading-authority change is performed by these commands.
g++ -O3 -std=c++17 original_v16/scan.cpp -o /tmp/h06r4p_scan
g++ -O3 -std=c++17 -shared -fPIC original_h06r_cycle4p/H06R4Q/race.cpp -o h06r4q_original_race.so
python verify_h06r4p_4q_dependencies.py
python verify_h06r4p_source.py
python verify_h06r4q_source.py
python test_h06r4p_native.py
python test_h06r4p_4q_native.py

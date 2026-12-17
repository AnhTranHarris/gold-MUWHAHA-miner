#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
# Restore exact 4S parent and pinned quote tapes first.
g++ -O3 -std=c++17 -shared -fPIC original_h06r_cycle4t/H06R4T/trace.cpp -o h06r4t_original_trace.so
python verify_h06r4t_source.py
python test_h06r4t_native.py

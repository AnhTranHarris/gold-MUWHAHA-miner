#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
# Restore exact 4T parent, original pinned quotes and source ledger archives.
g++ -O3 -std=c++17 -shared -fPIC original_h06r_cycle4u_4x/H06R4U/contracts.cpp -o h06r4u_original_contracts.so
python verify_h06r4u_source.py
python test_h06r4u_native.py

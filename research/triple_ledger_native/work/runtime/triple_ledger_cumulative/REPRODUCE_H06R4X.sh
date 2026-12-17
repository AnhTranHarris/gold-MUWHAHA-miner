#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
# Restore exact 4W parent and source tapes. Original context compiler output is supplied for the research runtime.
g++ -O3 -std=c++17 -shared -fPIC original_h06r_cycle3/context.cpp -o h06r4x_original_context.so
python verify_h06r4x_source.py
python test_h06r4x_native.py

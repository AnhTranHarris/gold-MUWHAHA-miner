#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
# Apply the exact predecessor archive; restore original quote and source domains.
(cd original_h06r_cycle4d && sha256sum -c SHA256SUMS)
g++ -O3 -std=c++17 -shared -fPIC original_h06r_cycle4d/surface.cpp -o h06r4d_original_surface.so
python verify_h06r4d_source.py

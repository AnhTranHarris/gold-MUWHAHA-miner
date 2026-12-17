#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
# Source-only candidate: apply to exact 4O cumulative parent with original quote tapes.
# Do not invoke original run.py directly: its main performs new fitting.
(cd original_h06r_cycle4b && sha256sum -c SHA256SUMS)
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
g++ -O3 -std=c++17 -shared -fPIC original_h06r_cycle4b/hazard.cpp -o "$build/hazard.so"
# Use the sealed compiled scanner for exact archived-output reproduction.
python verify_h06r4b_source.py

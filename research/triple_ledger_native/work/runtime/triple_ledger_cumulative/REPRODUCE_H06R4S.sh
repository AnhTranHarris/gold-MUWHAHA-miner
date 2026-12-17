#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
# Restore 4R and all original pinned dependencies as documented in REPRODUCE_H06R4R.sh.
python verify_h06r4s_source.py
python test_h06r4s_native.py

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
# Restore exact 4V parent and pinned original tapes and source-ledger inputs.
python verify_h06r4w_source.py
python test_h06r4w_native.py

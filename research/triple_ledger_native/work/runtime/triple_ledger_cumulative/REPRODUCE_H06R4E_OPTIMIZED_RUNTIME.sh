#!/usr/bin/env bash
# Run in a restored scratch copy of the exact 4E candidate, with pinned original quote/oracle/model inputs.
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export TL_PARENT_ENGINE="$PWD/engine_aovl_source_state_research.so"
bash build_h06r4e_optimized.sh
python -u test_h06r4e_optimized_protected.py 2
python -u run_ordinary_h06r4e_optimized.py 2 30000
python verify_h06r4e_optimized_receipts.py

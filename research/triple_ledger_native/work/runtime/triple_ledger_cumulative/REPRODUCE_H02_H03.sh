#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python build_h02_targets.py
python test_h02_ordinary_learning.py
python build_h03_readonly.py
python test_h03_pretraining.py

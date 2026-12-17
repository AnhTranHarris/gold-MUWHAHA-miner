#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
bash build_h06r4f_optimized.sh
g++ -std=c++17 -O3 -shared -fPIC original_h06r_dependencies/*CYCLE4F*/exit.cpp -o h06r4f_original_exit.so
# Optional isolated regression (already passed in this candidate).
# python build_h06r4f_observer_probe.py && python test_h06r4f_observer_probe.py
# Real native replay requires original pinned quote, oracle and predecessor data assets.
export TL_PARENT_ENGINE="$PWD/engine_aovl_source_state_research.so"
python -u run_ordinary_h06r4f_runtime.py 2 30000

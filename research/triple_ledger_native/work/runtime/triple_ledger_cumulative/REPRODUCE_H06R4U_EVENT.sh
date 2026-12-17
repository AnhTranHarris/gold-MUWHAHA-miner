#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
./build_h06r4u_event_engine.sh
python test_h06r4u_event_native.py
python run_ordinary_h06r4x_event_contract.py 2 30000

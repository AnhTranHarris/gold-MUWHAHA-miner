#!/usr/bin/env bash
# Restore the exact cumulative 4D parent and original pinned quote/oracle inputs first.
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
g++ -O3 -std=c++17 -shared -fPIC original_h06r_cycle4e/atlas.cpp -o h06r4e_original_atlas.so
python verify_h06r4e_source.py
python build_h06r4e_objective.py
python build_h06r4e_observer_probe.py
python test_h06r4e_observer_probe.py
python test_h06r4e_matured_probe.py
bash build_h06r4e_event_engine.sh
# Not yet passed: run separately in a restored scratch copy with sufficient resources.
# TL_PARENT_ENGINE="$PWD/engine_aovl_source_state_research.so" python test_h06r4e_protected_runtime.py 2
# TL_PARENT_ENGINE="$PWD/engine_aovl_source_state_research.so" python run_ordinary_h06r4e_runtime.py 2 30000

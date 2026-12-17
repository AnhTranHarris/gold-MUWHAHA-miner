#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for d in original_h04/* original_h05/* original_h06/*; do (cd "$d" && sha256sum -c SHA256SUMS); done
g++ -std=c++17 -O3 -shared -fPIC original_h04/*/engine.cpp -o h04_original_engine.so
g++ -std=c++17 -O3 -shared -fPIC original_h04/*/micro.cpp -o h04_original_micro.so
g++ -std=c++17 -O3 -shared -fPIC original_h05/*/engine.cpp -o h05_original_engine.so
g++ -std=c++17 -O3 -shared -fPIC original_h05/*/atlas.cpp -o h05_original_atlas.so
python build_h05_observer.py
g++ -std=c++17 -O3 -shared -fPIC original_h06/*/scan.cpp -o h06_original_scan.so
g++ -std=c++17 -O3 -shared -fPIC original_h06/*/memory.cpp -o h06_original_memory.so
python build_h06_observer.py
python verify_h04_h05_h06_historical.py
python test_h04_h05_h06_combined.py
# Original per-family native source and prefix checks are separately reproducible:
# python test_h04_pretraining.py; python test_h05_pretraining.py; python test_h06_pretraining.py

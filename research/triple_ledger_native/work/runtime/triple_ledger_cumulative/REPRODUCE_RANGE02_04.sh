#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONWARNINGS=ignore
g++ -O3 -std=c++17 -shared -fPIC original_range05/HFT_RANGE02/events.cpp -o range02_events.so
g++ -O3 -std=c++17 -shared -fPIC original_range05/HFT_RANGE02/local.cpp -o range02_local.so
g++ -O3 -std=c++17 -shared -fPIC range02_loss_events.cpp -o range02_loss_events.so
g++ -O3 -std=c++17 -shared -fPIC original_range05/HFT_RANGE03/original_scan.cpp -o range03_original_scan.so
g++ -O3 -std=c++17 -shared -fPIC original_range05/HFT_RANGE03/memory.cpp -o range03_memory.so
for i in adapt cohort confirmation; do g++ -O3 -std=c++17 -shared -fPIC original_range05/HFT_RANGE04/$i.cpp -o range04_$i.so; done
python range02_source_prior.py
python range03_04_source_teacher.py
python verify_range02_connection.py
python verify_range03_04_connection.py
python -c 'import run_range02_04_cumulative'

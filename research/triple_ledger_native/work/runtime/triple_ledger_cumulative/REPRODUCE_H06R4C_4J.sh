#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
# Exact original source files; no fit or training entry points invoked.
g++ -O3 -std=c++17 -shared -fPIC original_h06r_dependencies/HybridGate_H06R_CYCLE4A_APEEG_GRID_DIAGNOSTIC_20261128/grid.cpp -o h06r4a_original_grid.so
g++ -O3 -std=c++17 -shared -fPIC original_h06r_cycle4j/H06R4J/paired.cpp -o h06r4j_original_paired.so
python verify_h06r4c_historical.py
python - <<'PY'
from h06r4j_pretraining import *
s=PairedSource(W.parent/'tl_range05_scratch/raw/month02.bin',2);r=s.full_atlas();(W/'h06r4j_historical_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
PY
python test_h06r4c_4j_combined.py

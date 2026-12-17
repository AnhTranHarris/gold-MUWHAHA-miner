#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
(cd original_h06r_cycle4n && sha256sum -c SHA256SUMS)
g++ -std=c++17 -O3 -shared -fPIC original_h06r_cycle4n/dehv.cpp -o h06r4n_original.so
bash build_h06r4n_event_engine.sh
python verify_h06r4n_source.py
python test_h06r4n_event_native.py
# Regenerate only the original April V16 quote feature cache, not fitted models.
mkdir -p ../tl_gram_scratch
python - <<'PY2'
import numpy as np
np.load('v16_archive_union_all_months.npz')['f4'].astype('i4').tofile('../tl_gram_scratch/f4.bin')
PY2
cp v16_scan_original ../tl_gram_scratch/v16_scan
chmod +x ../tl_gram_scratch/v16_scan
../tl_gram_scratch/v16_scan ../tl_range05_scratch/raw/month04.bin ../tl_gram_scratch/f4.bin ../tl_gram_scratch/x4.bin ../tl_gram_scratch/y4.bin -1
python test_h06r4n_active.py
python run_ordinary_h06r4n_event.py 2 30000

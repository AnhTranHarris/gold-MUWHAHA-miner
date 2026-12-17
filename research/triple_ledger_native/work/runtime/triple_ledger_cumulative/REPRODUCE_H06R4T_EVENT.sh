#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
./build_h06r4t_event_engine.sh
python test_h06r4t_event_source.py
python test_h06r4t_event_native.py
python run_ordinary_h06r4x_event_trace.py 2 30000
python test_h06r4t_event_active.py
# Rebuild only the derived April V16 scanner cache from exact archived inputs.
mkdir -p ../tl_gram_scratch
python - <<'PY'
import numpy as np
np.load('v16_archive_union_all_months.npz')['f4'].astype('i4').tofile('../tl_gram_scratch/f4.bin')
PY
cp v16_scan_original ../tl_gram_scratch/v16_scan
chmod +x ../tl_gram_scratch/v16_scan
../tl_gram_scratch/v16_scan ../tl_range05_scratch/raw/month04.bin ../tl_gram_scratch/f4.bin ../tl_gram_scratch/x4.bin ../tl_gram_scratch/y4.bin -1
python test_h06r4t_event_unmatched.py

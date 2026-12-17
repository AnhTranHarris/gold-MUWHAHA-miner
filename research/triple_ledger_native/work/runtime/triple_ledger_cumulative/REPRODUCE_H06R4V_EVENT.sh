#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python test_h06r4v_event_native.py
python test_h06r4v_event_active.py
python test_h06r4v_teacher_folds.py
python run_ordinary_h06r4x_event_ledger.py 2 30000
# Regenerate only the original V16 scanner's derived May cache.
mkdir -p ../tl_gram_scratch
python - <<'PY'
import numpy as np
np.load('v16_archive_union_all_months.npz')['f5'].astype('i4').tofile('../tl_gram_scratch/f5.bin')
PY
cp v16_scan_original ../tl_gram_scratch/v16_scan
chmod +x ../tl_gram_scratch/v16_scan
../tl_gram_scratch/v16_scan ../tl_range05_scratch/raw/month05.bin ../tl_gram_scratch/f5.bin ../tl_gram_scratch/x5.bin ../tl_gram_scratch/y5.bin -1
python test_h06r4v_event_active_r99.py

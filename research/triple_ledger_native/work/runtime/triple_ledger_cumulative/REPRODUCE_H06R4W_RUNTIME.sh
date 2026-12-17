#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
# Original raw monthly <qii> tapes and prior source vaults must be present.
# Build the candidate engine using the archived, additive C++ builder.
bash build_h06r4w_event_engine.sh
python test_h06r4w_event_recurrence.py
python test_h06r4w_source_folds.py
python test_h06r4w_state_contract.py
python test_h06r4w_runtime_native.py
python run_ordinary_h06r4x_event_memory.py 2 30000
python test_h06r4w_empty_state_runtime.py
# May's exact original R99 scanner cache, as used in 4V.
mkdir -p ../tl_gram_scratch
python - <<'PY'
import numpy as np
np.load('v16_archive_union_all_months.npz')['f5'].astype('i4').tofile('../tl_gram_scratch/f5.bin')
PY
cp v16_scan_original ../tl_gram_scratch/v16_scan
chmod +x ../tl_gram_scratch/v16_scan
../tl_gram_scratch/v16_scan ../tl_range05_scratch/raw/month05.bin ../tl_gram_scratch/f5.bin ../tl_gram_scratch/x5.bin ../tl_gram_scratch/y5.bin -1
python test_h06r4w_active_teacher_runtime.py

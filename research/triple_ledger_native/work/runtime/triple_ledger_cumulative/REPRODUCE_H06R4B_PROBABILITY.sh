#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
# Apply the predecessor deltas exactly, restore the original nine quote tapes.
# Reconstruct only the original V16 March input cache if unavailable.
mkdir -p ../tl_gram_scratch
python - <<'PY'
import numpy as np
np.load('v16_archive_union_all_months.npz')['f3'].astype('i4').tofile('../tl_gram_scratch/f3.bin')
PY
./v16_scan_original ../tl_range05_scratch/raw/month03.bin ../tl_gram_scratch/f3.bin ../tl_gram_scratch/x3.bin ../tl_gram_scratch/y3.bin -1
python test_h06r4b_probability_source.py
python test_h06r4b_active_probability.py
python run_ordinary_h06r4b_probability.py 2 30000

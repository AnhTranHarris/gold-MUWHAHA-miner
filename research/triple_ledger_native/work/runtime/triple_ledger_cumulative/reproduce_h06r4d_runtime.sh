#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
# Requires the original parent tree, quote tapes and protected reference files.
# Existing restored models must match their original archive-member pins.
python - <<'PY'
import hashlib,json,pathlib
r=json.load(open('h06r4d_plerci_original_dependency_restore.json'))
for a in r.values():
 for name,h in a['restored_members'].items():
  assert hashlib.sha256(pathlib.Path(name).read_bytes()).hexdigest()==h,name
PY
bash build_h06r4d_event_engine.sh
python build_h06r4d_observer_probe.py
python test_h06r4d_surface_probe.py
python test_h06r4d_event_policy_probe.py
python test_h06r4d_active_policy_probe.py 6
python test_h06r4d_active_policy_probe.py 8
python run_ordinary_h06r4d_runtime.py 2 30000
# Rebuild original missing input caches, not fitted models.
mkdir -p ../tl_gram_scratch
c++ -O3 -std=c++17 original_v16/scan.cpp -o ../tl_gram_scratch/v16_scan
python - <<'PY'
import numpy as np
z=np.load('v16_archive_union_all_months.npz')
for m in (6,8):z[f'f{m}'].astype('i4').tofile(f'../tl_gram_scratch/f{m}.bin')
PY
for m in 6 8; do
 ../tl_gram_scratch/v16_scan "../tl_range05_scratch/raw/month0${m}.bin" "../tl_gram_scratch/f${m}.bin" "../tl_gram_scratch/x${m}.bin" "../tl_gram_scratch/y${m}.bin" 0
 python test_h06r4d_active_runtime.py "$m"
done

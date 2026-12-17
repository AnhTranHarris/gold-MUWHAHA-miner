#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
# Requires exact 4N cumulative parent and original quote/April V16 cache.
(cd original_h06r_cycle4o && sha256sum -c SHA256SUMS)
python verify_h06r4o_source.py
python verify_h06r4o_independent.py
python verify_h06r4o_aggregate.py
python test_h06r4o_event_native.py
python test_h06r4o_active.py
python run_ordinary_h06r4o_event.py 2 30000

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
# Source-pinned raw tapes at ../tl_range05_scratch/raw and the two exact oracle ZIPs
# at ../TL_V16_MASK_REPAIR_WORK/archives; original 4P–4S archive extracted into
# original_h06r_cycle4p. No fits and no authority changes.
g++ -O3 -std=c++17 -shared -fPIC -Ioriginal_v16 original_h06r_cycle4p/H06R4R/project.cpp -o h06r4r_original_project.so
python verify_h06r4r_source.py
python test_h06r4r_native.py

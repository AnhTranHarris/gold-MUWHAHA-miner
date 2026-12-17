#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -u verify_range01_teacher.py
python -u range01_original_teacher.py
python -u verify_range05_independent.py
python -c 'import run_range_teacher_cumulative; print("cumulative driver compiled")'

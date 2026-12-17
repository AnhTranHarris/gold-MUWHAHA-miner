#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 AOVL_V2_SOURCE="$PWD/original_v2"
python -u focused_observed.py v8

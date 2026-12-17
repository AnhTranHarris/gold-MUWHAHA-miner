#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -u test_r99_historical_gram_loader.py
# optional path to pinned restored monthly binaries: actual February research witness
if [[ $# -ge 1 ]]; then python -u test_r99_gram_native_research.py "$1"; fi
# full historical recovery (not training): scratch directory and pinned monthly raw directory
if [[ $# -ge 2 ]]; then
 for mode in 0 1; do python -u recover_r99_historical_gram.py "$PWD" "$2" "$1" "$mode"; done
fi

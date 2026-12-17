#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
# Requires pinned original monthly raw quote arrays at RAW_DIR (default /tmp/aovl16/raw)
# and sibling extracted freeze and H01 directories; see README and source receipts.
for s in grid probability probability_eval; do g++ -O3 -std=c++17 -shared -fPIC "$s.cpp" -o "$s.so"; done
for m in {1..9}; do python run.py "$m"; done
for m in {1..9}; do python probability.py "$m"; done
for m in {2..9}; do python calibration_audit.py "$m"; done
for m in {1..9}; do python verify.py "$m"; done
python summarize.py

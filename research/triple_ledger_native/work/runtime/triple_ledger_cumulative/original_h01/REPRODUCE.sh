#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Requires pinned raw bins, original source archives and extracted frozen entry release.
# HG_BASE and HG_RAW may be set to alternate locations (summarize.py expects freeze beside this directory).
export H01_SO="${H01_SO:-/dev/shm/h01.so}"
g++ -O3 -std=c++17 -shared -fPIC lifecycle.cpp -o "$H01_SO"
for m in $(seq 1 9); do
  python research.py "$m"
  python selective.py "$m"
  python verify.py "$m"
done
python summarize.py

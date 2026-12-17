#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
: "${HG_BASE:=/mnt/data}"
: "${HG_RAW:=/tmp/aovl16/raw}"
export HG_BASE HG_RAW OPENBLAS_NUM_THREADS=1
g++ -O3 -std=c++17 scan.cpp -o /tmp/h00_scan
g++ -O3 -std=c++17 transition.cpp -o /tmp/h00_transition
python audit.py
python transitions.py

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
T=$(realpath "${1:?existing R124 source recovery scratch directory}");V=$(realpath "${2:?verified original v11 archive}");Q=$(realpath "${3:?pinned July quote binary; August sibling required}")
mkdir -p "$T/r61_native/AOVL30_v12"
cp -a original_v17/src/AOVL30_v6 original_v17/src/AOVL30_v8 "$T/r61_native/"
cp original_v12/scan.cpp "$T/r61_native/AOVL30_v12/scan.cpp"
g++ -O3 -std=c++17 "$T/r61_native/AOVL30_v12/scan.cpp" -o "$T/r61_scan"
"$T/r61_scan" "$T/n7.bin" "$T/e7.events" "$Q" "$T/r61_july"
python -u recover_r61_mode5.py "$T" "$V" "$Q"
python -u test_r61_mode5_connection.py

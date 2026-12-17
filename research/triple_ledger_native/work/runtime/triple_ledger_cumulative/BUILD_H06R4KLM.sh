#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
scratch="$(mktemp -d)";trap 'rm -rf "$scratch"' EXIT
for x in K L M; do unzip -oq original_h06r_cycle4n/*4${x}_*.zip -d "$scratch"; done
g++ -std=c++17 -O3 -shared -fPIC "$scratch/H06R4L/atri.cpp" -o h06r4l_original_atri.so
g++ -std=c++17 -O3 -shared -fPIC "$scratch/H06R4M/structure.cpp" -o h06r4m_original_structure.so
python -m py_compile h06r4k_connection.py h06r4lm_connection.py

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
P=original_ln/original/LN15_LN16; R=original_ln/original/LN04_LN12_R1
for s in ln15 ln16; do g++ -O3 -std=c++17 -fopenmp -I"$P" "${s}_probe.cpp" -lz -o "${s}_probe"; done
g++ -O3 -std=c++17 -fopenmp "$P/scanner.cpp" -lz -o ln15_original
g++ -O3 -std=c++17 -fopenmp "$P/grid.cpp" -lz -o ln16_original
g++ -O3 -std=c++17 -fopenmp "$R/rebuild.cpp" -lz -o ln_r1_original

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
for d in E01_E06 E08_E12 forensics; do (cd "original_early_exit/$d" && sha256sum -c SHA256SUMS --quiet); done
CXX=${CXX:-g++}
"$CXX" -O3 -std=c++17 -shared -fPIC original_early_exit/E01_E06/features.cpp -o early_exit_features_original.so
"$CXX" -O3 -std=c++17 -shared -fPIC original_early_exit/E01_E06/stream_early.cpp -o early_exit_stream_original.so
"$CXX" -O3 -std=c++17 -shared -fPIC original_early_exit/E08_E12/barrier.cpp -o early_exit_barrier_original.so
"$CXX" -O3 -std=c++17 -shared -fPIC original_early_exit/E08_E12/stream_barrier.cpp -o early_exit_barrier_stream_original.so
"$CXX" -O3 -std=c++17 -shared -fPIC original_e07/E07/geometry.cpp -o early_exit_geometry_original.so

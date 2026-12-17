#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
(cd original_h00 && sha256sum -c SHA256SUMS --quiet)
(cd original_h01 && sha256sum -c SHA256SUMS --quiet)
${CXX:-g++} -O3 -std=c++17 original_h00/scan.cpp -o h00_original_scan
${CXX:-g++} -O3 -std=c++17 original_h00/transition.cpp -o h00_original_transition
${CXX:-g++} -O3 -std=c++17 -shared -fPIC original_h01/lifecycle.cpp -o h01_original_lifecycle.so

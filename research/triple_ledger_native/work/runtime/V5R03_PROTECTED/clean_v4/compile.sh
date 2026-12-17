#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
for x in original_competition original_paired stream_release; do g++ -O3 -std=c++17 -shared -fPIC "$x.cpp" -o "$x.so"; done
g++ -O2 -std=c++17 verify_activation.cpp -o verify_activation

g++ -O3 -std=c++17 -shared -fPIC path_diagnostics.cpp -o path_diagnostics.so

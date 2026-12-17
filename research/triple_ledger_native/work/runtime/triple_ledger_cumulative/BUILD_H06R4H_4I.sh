#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
H=$(find original_h06r_dependencies -path '*/H06R4H/engine.cpp' -print -quit)
I=$(find original_h06r_dependencies -path '*/H06R4I/targets.cpp' -print -quit)
test -n "$H" && test -n "$I"
g++ -O3 -std=c++17 -shared -fPIC "$H" -o h06r4h_original_clock.so
g++ -O3 -std=c++17 -shared -fPIC "$I" -o h06r4i_original_targets.so
g++ -O3 -std=c++17 -shared -fPIC h06r4i_signed_targets.cpp -o h06r4i_signed_targets.so
python -m py_compile h06r4hi_connection.py h06r4hi_native_frontier.py run_h06r4h_4i_connection.py run_h06r4hi_focused_frontier.py

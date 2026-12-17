#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Exact recovered original sources; no original C++ source changes.
mkdir -p ddei_family_native
cxx=${CXX:-g++}
"$cxx" -std=c++17 -shared -fPIC -O2 original_ddei04_05/DDEI04/geometry.cpp -o ddei_family_native/geometry.so
"$cxx" -std=c++17 -shared -fPIC -O2 -Ioriginal_v16 original_ddei04_05/DDEI04/original99.cpp -o ddei_family_native/original99.so
"$cxx" -std=c++17 -shared -fPIC -O2 original_ddei14_15/DDEI14/phase.cpp -o ddei_family_native/phase.so
"$cxx" -std=c++17 -shared -fPIC -O2 -Ioriginal_ddei06/DDEI06 original_ddei14_15/DDEI15/engine_fast.cpp -o ddei_family_native/engine_fast.so

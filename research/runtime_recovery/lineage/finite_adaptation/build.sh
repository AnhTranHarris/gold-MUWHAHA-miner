#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
CXX="${CXX:-g++}"
"$CXX" -std=c++17 -O3 -DNDEBUG -fPIC -shared r62_finite.cpp -o r62_finite.so
"$CXX" -std=c++17 -O3 -DNDEBUG -fPIC -shared v13_finite.cpp -o v13_finite.so

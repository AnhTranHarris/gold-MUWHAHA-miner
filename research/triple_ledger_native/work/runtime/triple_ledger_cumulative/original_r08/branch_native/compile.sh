#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
for x in original_competition original_paired stream_release; do g++ -O3 -std=c++17 -shared -fPIC "$x.cpp" -o "$x.so"; done

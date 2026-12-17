#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
g++ -O3 -std=c++17 -fno-fast-math -ffp-contract=off -shared -fPIC surface.cpp -o surface_native.so

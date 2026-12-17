#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
g++ -O3 -std=c++17 -fno-fast-math -ffp-contract=off -shared -fPIC book_counter.cpp -o book_counter_native.so

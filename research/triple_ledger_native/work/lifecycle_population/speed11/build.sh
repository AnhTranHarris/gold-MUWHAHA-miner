#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
g++ -O3 -ffp-contract=off -fno-fast-math -std=c++17 -shared -fPIC group.cpp -o group.so

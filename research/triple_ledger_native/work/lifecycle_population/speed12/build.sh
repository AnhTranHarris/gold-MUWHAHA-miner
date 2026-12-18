#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
g++ -std=c++17 -O3 -fPIC -shared -fno-fast-math -ffp-contract=off -pthread graph.cpp -o graph.so

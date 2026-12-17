#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
g++ -O3 -std=c++17 -fPIC -shared -fno-fast-math -ffp-contract=off stage_routes.cpp -o stage_routes.so

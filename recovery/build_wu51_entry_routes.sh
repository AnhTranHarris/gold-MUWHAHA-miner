#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../work/lifecycle_population/warm_lifecycle"
g++ -O3 -std=c++17 -fPIC -shared -fno-fast-math -ffp-contract=off wu51_entry_routes.cpp -o _wu51_entry_routes.so

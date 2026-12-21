#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
g++ -O3 -ffp-contract=off -std=c++17 -fPIC -shared owner.cpp -o owner.so
ldd owner.so

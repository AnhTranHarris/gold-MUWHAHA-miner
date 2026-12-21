#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
g++ -O3 -ffp-contract=off -std=c++17 -shared -fPIC owner.cpp ../finite_adaptation/r62_finite.cpp ../finite_adaptation/v13_finite.cpp -o owner.next.so
mv owner.next.so owner.so

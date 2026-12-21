#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
g++ -std=c++17 -O3 -ffp-contract=off -fPIC -shared owner.cpp -o r5_kernel.so
g++ -std=c++17 -O3 -ffp-contract=off -fPIC -shared ../source_heads/packet.cpp -o ../source_heads/packet.so
ldd r5_kernel.so
ldd ../source_heads/packet.so

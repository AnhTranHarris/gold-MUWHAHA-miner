#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
g++ -O3 -std=c++17 -ffp-contract=off -shared -fPIC "$D/policy_fusion.cpp" -o "$D/policy_fusion.so"

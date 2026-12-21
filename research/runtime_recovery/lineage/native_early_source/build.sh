#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
: "${1:?protected runtime path required}"
g++ -O3 -std=c++17 -ffp-contract=off -shared -fPIC -I"$1" owner.cpp -o owner.so

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
clang++ -std=c++17 -O1 -shared -fPIC G/receiver.cpp -o G/receiver.so
clang++ -std=c++17 -O1 -shared -fPIC geometry/receiver.cpp -o geometry/receiver.so

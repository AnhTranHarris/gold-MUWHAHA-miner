#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
"${CXX:-g++}" -O3 -std=c++17 -fPIC -shared -Wall -Wextra -Werror "$D/changed_rows.cpp" -o "$D/changed_rows.so"

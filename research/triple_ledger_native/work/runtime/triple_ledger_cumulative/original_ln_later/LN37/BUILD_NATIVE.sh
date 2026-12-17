#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
out=${1:-/tmp/ln37};mkdir -p "$out"
cxx=${CXX:-g++};common=(-std=c++17 -O3 -Wall -Wextra -Werror -I../LN36)
"$cxx" "${common[@]}" scan.cpp -o "$out/scan"
"$cxx" "${common[@]}" replay.cpp -o "$out/replay"
"$cxx" "${common[@]}" follow_scan.cpp -o "$out/follow_scan"
"$cxx" "${common[@]}" ../LN36/ordinal_grade.cpp -o "$out/grade"

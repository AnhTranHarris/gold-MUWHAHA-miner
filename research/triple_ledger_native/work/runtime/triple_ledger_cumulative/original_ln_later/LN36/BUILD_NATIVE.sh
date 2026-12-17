#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
B="${1:-/tmp/ln36-native}"; mkdir -p "$B"
for pair in 'scan scan' 'events events' 'runtime_replay runtime' 'forward_replay forward' 'ordinal_replay ordinal' 'ordinal_grade ordinal_grade'; do
 read -r src exe <<< "$pair"; g++ -O3 -std=c++17 -Wall -Wextra -Werror "$src.cpp" -o "$B/$exe"
done

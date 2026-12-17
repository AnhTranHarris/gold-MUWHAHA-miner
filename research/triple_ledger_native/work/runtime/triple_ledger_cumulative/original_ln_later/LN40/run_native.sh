#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p /tmp/ln40
g++ -O3 -std=c++17 -Wall -Wextra -Werror -I../LN36 entry_replay.cpp -o /tmp/ln40/entry_replay
printf '%s\n' {01..09} | xargs -P 4 -I{} bash -c '/tmp/ln40/entry_replay /tmp/ln35/month{}.bin /tmp/ln40/native{}.bin ../LN36/results/portable 3 -1 2>/tmp/ln40/native{}.log'
python native_verify.py

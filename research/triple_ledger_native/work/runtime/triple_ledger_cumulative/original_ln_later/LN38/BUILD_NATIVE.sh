#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p /tmp/ln38
for src in scan base_scan replay; do g++ -O3 -std=c++17 -Wall -Wextra -Werror "$src.cpp" -o "/tmp/ln38/$src"; done

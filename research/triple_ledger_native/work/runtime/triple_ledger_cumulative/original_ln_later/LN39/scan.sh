#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
g++ -O3 -std=c++17 -Wall -Wextra -Werror scan.cpp -o /tmp/ln39/scan
for m in {01..09}; do /tmp/ln39/scan /tmp/ln35/month$m.bin /tmp/ln36/query$m.bin /tmp/ln38/idx$m.bin /tmp/ln39/base$m.bin /tmp/ln39/fx$m.bin; echo $m; done

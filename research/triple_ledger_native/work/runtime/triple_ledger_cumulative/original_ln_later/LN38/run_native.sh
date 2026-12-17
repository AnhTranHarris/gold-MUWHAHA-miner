#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
for m in {01..09}; do
 /tmp/ln38/replay /tmp/ln35/month$m.bin /tmp/ln38/ord$m.bin ../LN36/results/portable -0.14721107482910156 6
 /tmp/ln36/ordinal_grade /tmp/ln35/month$m.bin /tmp/ln38/ord$m.bin /tmp/ln38/ordy$m.bin
done

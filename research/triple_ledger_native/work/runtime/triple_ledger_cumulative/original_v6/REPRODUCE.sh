#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Requires verified existing parent caches, exact raw monthly binaries and fitted parent directories.
mkdir -p /tmp/aovl6
for x in decision replay stream ledger; do g++ -std=c++17 -O3 -Wall -Wextra "$x.cpp" -o "/tmp/aovl6/$x"; done
for m in {1..9}; do
  /tmp/aovl6/decision "/tmp/aovl2/raw/month0$m.bin" "/tmp/aovl2/work/rows0$m.bin" "/tmp/aovl6/decision0$m.bin"
  rm -f "/tmp/aovl6/input$m.bin"
done
python dual.py
python stream_features.py
for m in {1..9}; do
  /tmp/aovl6/replay "/tmp/aovl6/input$m.bin" "/tmp/aovl6/m${m}_"
  /tmp/aovl6/stream "/tmp/aovl6/input$m.bin" "/tmp/aovl6/stream$m.bin" "/tmp/aovl6/m${m}_"
  /tmp/aovl6/ledger "/tmp/aovl6/input$m.bin" "/tmp/aovl6/m${m}_Stream_experts.bin" "/tmp/aovl2/raw/month0$m.bin" "/tmp/aovl6/peaks$m.bin"
done
python grade.py
python qa_preserve.py

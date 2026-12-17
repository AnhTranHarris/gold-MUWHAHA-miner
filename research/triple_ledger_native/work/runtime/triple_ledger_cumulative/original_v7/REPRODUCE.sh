#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Requires verified exact original monthly quotes and the existing v5/v6 inference and input caches.
# Run in scratch. No parent input or model files are modified.
mkdir -p /tmp/aovl7/broad_run
for prog in geometry router; do g++ -std=c++17 -O3 -Wall -Wextra "$prog.cpp" -o "/tmp/aovl7/$prog"; done
for m in {1..9}; do
  ln -sf /tmp/aovl6/input$m.bin /tmp/aovl7/input$m.bin
  ln -sf /tmp/aovl6/m${m}_Stream_experts.bin /tmp/aovl7/parent$m.bin
  ln -sf /tmp/aovl6/m${m}_Dual_broad.bin /tmp/aovl7/broad$m.bin
  ln -sf /tmp/aovl6/input$m.bin /tmp/aovl7/broad_run/input$m.bin
  ln -sf /tmp/aovl6/m${m}_Dual_broad.bin /tmp/aovl7/broad_run/parent$m.bin
  ln -sf /tmp/aovl6/m${m}_Dual_broad.bin /tmp/aovl7/broad_run/broad$m.bin
  /tmp/aovl7/geometry /tmp/aovl6/input$m.bin /tmp/aovl2/raw/month0$m.bin /tmp/aovl7/geometry$m.bin
  rm -f /tmp/aovl7/heads$m.bin /tmp/aovl7/broad_run/heads$m.bin
done
python fit.py
/tmp/aovl7/router /tmp/aovl7/ /tmp/aovl7/
python grade.py
python broad.py
/tmp/aovl7/router /tmp/aovl7/broad_run/ /tmp/aovl7/broad_run/
python broad_grade.py
python qa.py
python preserve_broad.py

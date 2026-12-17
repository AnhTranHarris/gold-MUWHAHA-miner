#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c DEPENDENCIES.sha256
mkdir -p /tmp/aovl12
for x in scan path_labels; do g++ -O3 -std=c++17 "$x.cpp" -o "/tmp/aovl12/$x"; done
g++ -O3 -std=c++17 -shared -fPIC router.cpp -o /tmp/aovl12/router.so
for m in {1..9}; do
 /tmp/aovl12/scan /tmp/aovl7/input$m.bin /tmp/aovl11/e$m.events /tmp/aovl2/raw/month0$m.bin /tmp/aovl12/m$m
 /tmp/aovl12/path_labels /tmp/aovl7/input$m.bin /tmp/aovl11/e$m.events /tmp/aovl2/raw/month0$m.bin /tmp/aovl12/path$m
done
python verify.py
python research.py
python path_research.py
python cooperate.py
python regrade.py
python finalize.py

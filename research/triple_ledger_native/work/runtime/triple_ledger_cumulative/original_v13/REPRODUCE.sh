#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c DEPENDENCIES.sha256
mkdir -p /tmp/aovl13/sealed
unzip -qo /mnt/data/AOVL30_v12_independent_buy_sell_research.zip -d /tmp/aovl13/sealed
(cd /tmp/aovl13/sealed/AOVL30_v12 && sha256sum -c SHA256SUMS)
for x in scan neighbor; do g++ -O3 -std=c++17 "$x.cpp" -o "/tmp/aovl13/$x"; done
g++ -O3 -std=c++17 -shared -fPIC router.cpp -o /tmp/aovl13/router.so
for m in {1..9}; do /tmp/aovl13/scan /tmp/aovl7/input$m.bin /tmp/aovl11/e$m.events /tmp/aovl2/raw/month0$m.bin /tmp/aovl13/m$m; done > scan_receipt.csv
for m in {1..9}; do /tmp/aovl13/neighbor /tmp/aovl13/m$m.rows /tmp/aovl2/raw/month0$m.bin /tmp/aovl13/m$m.neighbor; done > neighbor_receipt.csv
sha256sum -c GENERATED_CACHES.sha256
for pair in '1 3' '4 5' '6 7' '8 9'; do python research.py $pair; done
for pair in '1 3' '4 6' '7 9'; do python formation.py $pair; done
python verify.py
python preserve.py

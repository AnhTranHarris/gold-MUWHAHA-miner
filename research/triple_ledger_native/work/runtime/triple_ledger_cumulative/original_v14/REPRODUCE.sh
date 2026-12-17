#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c DEPENDENCIES.sha256
mkdir -p /tmp/aovl14/sealed
unzip -qo /mnt/data/AOVL30_v13_independent_transition_research.zip -d /tmp/aovl14/sealed
(cd /tmp/aovl14/sealed/AOVL30_v13 && sha256sum -c SHA256SUMS)
g++ -O3 -std=c++17 scan.cpp -o /tmp/aovl14/scan
g++ -O3 -std=c++17 -shared -fPIC router.cpp -o /tmp/aovl14/router.so
for m in {1..9}; do /tmp/aovl14/scan /tmp/aovl13/m$m.rows /tmp/aovl2/raw/month0$m.bin /tmp/aovl14/m$m; done > scan_receipt.csv
sha256sum -c GENERATED_CACHES.sha256
for pair in '1 3' '4 5' '6 7' '8 8' '9 9'; do python research.py $pair; done
python verify.py
python forensic_expand.py

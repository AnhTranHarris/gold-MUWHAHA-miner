#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c DEPENDENCIES.sha256
mkdir -p /tmp/aovl15/sealed
unzip -qo /mnt/data/AOVL30_v14_reversal_competition_research.zip -d /tmp/aovl15/sealed
(cd /tmp/aovl15/sealed/AOVL30_v14 && sha256sum -c SHA256SUMS)
g++ -O3 -std=c++17 topology.cpp -o /tmp/aovl15/topology
g++ -O3 -std=c++17 -shared -fPIC router.cpp -o /tmp/aovl15/router.so
for m in {1..9}; do /tmp/aovl15/topology /tmp/aovl14/m$m.rows /tmp/aovl2/raw/month0$m.bin /tmp/aovl15/m$m.top; done
sha256sum -c GENERATED_CACHES.sha256
# Fresh scratch history, not archival source. Only delete the known temporary checkpoints.
rm -f /tmp/aovl15/history_{1,2,3,4,5,6,7,8,9}.pkl /tmp/aovl15/state_{1,2,3,4,5,6,7,8,9}.pkl
for m in {1..9}; do python research.py "$m" "$m"; done
for m in {1..9}; do python state_research.py "$m" "$m"; done
python verify.py

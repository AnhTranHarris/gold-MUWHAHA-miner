#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
O=$(pwd); T=/tmp/aovl17; V=/tmp/aovl16
sha256sum -c ARCHIVES.sha256
mkdir -p "$T" "$V/raw" "$T/sealed" /tmp/recovery
unzip -qo /mnt/data/AOVL30_v16_nonlinear_policy_value_research.zip -d "$T/sealed"
(cd "$T/sealed/AOVL30_v16" && sha256sum -c SHA256SUMS)
if ! sha256sum -c RAW_QUOTES.sha256; then
 g++ -O3 -std=c++17 "$T/sealed/AOVL30_v16/restore.cpp" -lz -o "$V/restore"
 for p in /mnt/data/GoldMuwahaha_R9_TickLog_REAL_TESTER_*.csv.gz; do
  i=$(basename "$p" | sed -E 's/.*part([0-9]+)_of.*/\1/'); echo "$p $V/raw/p$i"
 done | xargs -n2 -P3 "$V/restore"
 for m in {1..9}; do cat "$V"/raw/p*_${m}.bin > "$V/raw/month0$m.bin"; done
 sha256sum -c RAW_QUOTES.sha256
fi
# Reconstruct archived proposal anchors in scratch, not the predecessor working directory.
for v in 11 12 13 14 15; do
 unzip -qo /mnt/data/AOVL30_v${v}_*.zip -d /tmp/recovery
 (cd /tmp/recovery/AOVL30_v${v} && sha256sum -c SHA256SUMS)
done
sed "s|/mnt/data/AOVL30_v16'|$T'|" "$T/sealed/AOVL30_v16/prepare.py" > "$T/prepare.py"
python "$T/prepare.py"
# Reuse original candidate generators, exact recovered cache checks.
g++ -O3 -std=c++17 -I "$O" native.cpp -o "$T/native"
g++ -O3 -std=c++17 src/AOVL30_v11/events.cpp -o "$T/scan11"
for v in 13 14; do g++ -O3 -std=c++17 src/AOVL30_v$v/scan.cpp -o "$T/scan$v"; done
g++ -O3 -std=c++17 src/AOVL30_v15/topology.cpp -o "$T/topology"
g++ -O3 -std=c++17 regime.cpp -o "$T/regime"
g++ -O3 -std=c++17 -shared -fPIC engine.cpp -o "$T/engine.so"
for m in {1..9}; do
 bash recover.sh "$m"
 "$T/topology" "$T/m$m.rows" "$V/raw/month0$m.bin" "$T/m$m.top"
 "$T/regime" "$T/m$m.rows" "$V/raw/month0$m.bin" "$T/m$m.reg"
done
sha256sum -c RECOVERED.sha256
sha256sum -c REGIME.sha256
for m in {1..9}; do python research.py "$m"; done
for m in {1..9}; do python regime_research.py "$m"; done
python verify.py
python summarize.py

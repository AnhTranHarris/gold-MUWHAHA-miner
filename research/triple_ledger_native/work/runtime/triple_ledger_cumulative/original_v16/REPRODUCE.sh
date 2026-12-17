#!/usr/bin/env bash
set -euo pipefail
# Run in the mounted /mnt/data/AOVL30_v16 directory. Uses only scratch caches and source archives.
cd /mnt/data/AOVL30_v16
sha256sum -c ARCHIVES.sha256
mkdir -p /tmp/aovl16/raw /tmp/recovery
for v in 11 12 13 14 15; do
 unzip -qo /mnt/data/AOVL30_v${v}_*.zip -d /tmp/recovery
 (cd /tmp/recovery/AOVL30_v${v}; sha256sum -c SHA256SUMS)
done
if ! sha256sum -c RAW_QUOTES.sha256; then
 g++ -O3 -std=c++17 restore.cpp -lz -o /tmp/aovl16/restore
 for p in /mnt/data/GoldMuwahaha_R9_TickLog_REAL_TESTER_*.csv.gz; do
  i=$(basename "$p" | sed -E 's/.*part([0-9]+)_of.*/\1/'); echo "$p /tmp/aovl16/raw/p$i"
 done | xargs -n2 -P4 /tmp/aovl16/restore
 for m in {1..9}; do cat /tmp/aovl16/raw/p*_${m}.bin > /tmp/aovl16/raw/month0$m.bin; done
 sha256sum -c RAW_QUOTES.sha256
fi
g++ -O3 -std=c++17 scan.cpp -o /tmp/aovl16/scan
g++ -O3 -std=c++17 -shared -fPIC competition.cpp -o /tmp/aovl16/competition.so
cp /tmp/aovl16/competition.so /tmp/aovl16/competition2.so
python prepare.py
for m in {1..9}; do /tmp/aovl16/scan /tmp/aovl16/raw/month0$m.bin /tmp/aovl16/f$m.bin /tmp/aovl16/x$m.bin /tmp/aovl16/y$m.bin 0; done
python verify_sources.py
for m in {1..9}; do python research.py "$m" "$m"; done
for m in {1..9}; do python policy_research.py "$m" "$m"; done
python verify.py
python independent_grade.py

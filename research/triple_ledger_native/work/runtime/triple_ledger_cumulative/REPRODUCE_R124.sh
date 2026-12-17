#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
T="${1:?scratch directory containing original complete source stages}"
RAW="${2:?directory of pinned complete monthly quote binaries}"
# Recover original populations and stage geometry using exact archived code, no training.
mkdir -p "$T"
T=$(realpath "$T"); RAW=$(realpath "$RAW")
cd original_v17
g++ -O3 -std=c++17 native.cpp -o "$T/native"
g++ -O3 -std=c++17 src/AOVL30_v11/events.cpp -o "$T/scan11"
g++ -O3 -std=c++17 src/AOVL30_v13/scan.cpp -o "$T/scan13"
g++ -O3 -std=c++17 src/AOVL30_v14/scan.cpp -o "$T/scan14"
cd ..
g++ -O3 -std=c++17 original_v19/stages.cpp -o "$T/stages"
for m in {2..9}; do
 q="$RAW/month0$m.bin"
 exp=$(grep "month0$m.bin$" original_v19/RAW_QUOTES.sha256 | cut -d' ' -f1)
 echo "$exp  $q" | sha256sum -c -
 "$T/native" "$q" "$T/n$m.bin"
 "$T/scan11" "$T/n$m.bin" "$q" "$T/e$m"
 "$T/scan13" "$T/n$m.bin" "$T/e$m.events" "$q" "$T/c$m"
 "$T/scan14" "$T/c$m.rows" "$q" "$T/m$m"
 exp=$(grep " /tmp/aovl17/m$m.rows$" original_v19/RECOVERED.sha256 | cut -d' ' -f1)
 echo "$exp  $T/m$m.rows" | sha256sum -c -
 "$T/stages" "$T/m$m.rows" "$q" "$T/m$m"
done
python -u recover_r124.py "$T" "$RAW" 3 4 5 6 7 8 9
g++ -O3 -std=c++17 -shared -fPIC r124_received_fixture.cpp -o r124_received_fixture.so
python -u test_r124_received.py "$T" "$RAW" 3 4 5 6 7 8 9

#!/bin/bash
set -euo pipefail
m=$1; O=$(cd "$(dirname "$0")" && pwd); T=/tmp/aovl21; mkdir -p "$T"
if [ -e "$O/renewal_done$m" ]; then exit 0; fi
if [ ! -x "$T/renewal" ]; then g++ -O3 -std=c++17 "$O/renewal.cpp" -o "$T/renewal"; fi
if [ ! -x "$T/audit" ]; then g++ -O3 -std=c++17 /mnt/data/AOVL30_v20/audit.cpp -o "$T/audit"; fi
if [ "$m" -ge 2 ]; then
  prev=("/tmp/aovl16/raw/month$(printf '%02d' "$((m-1))").bin")
  if [ "$m" -ge 3 ]; then prev+=("/tmp/aovl16/raw/month$(printf '%02d' "$((m-2))").bin"); fi
  "$T/renewal" "/tmp/aovl17/m$m.rows" "/tmp/aovl16/raw/month$(printf '%02d' "$m").bin" "$T/renewal$m" "${prev[@]}" > "$O/renewal_scan$m.csv"
fi
python "$O/renewal_research.py" "$m"
rm -f "$T/renewal$m.states" "$T/renewal$m.waitstates" "$T/renewal$m.table" "$T/wait$m.f" "$T/wait$m.g"

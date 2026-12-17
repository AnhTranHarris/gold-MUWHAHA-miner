#!/usr/bin/env bash
# Read-only original source and quote inputs; emit regenerable derived labels to scratch.
set -euo pipefail
W=$(cd "$(dirname "$0")" && pwd)
S=${1:-"$W/../tl_r66_scratch"}; Q=${2:-"$W/../tl_range05_scratch/raw"}; T=${3:-"$W/../tl_v12_complete_work"}
mkdir -p "$T"
g++ -std=c++17 -O3 "$W/v12_scan_original.cpp" -o "$T/source_scan"
g++ -std=c++17 -O3 "$W/v12_labels_original.cpp" -o "$T/source_labels"
g++ -std=c++17 -O3 "$W/v12_signed_reference_labels.cpp" -o "$T/dual_labels"
for m in {1..9}; do
 printf -v mm '%02d' "$m"
 # January directional geometry was absent in the earlier scratch cache; the
 # exact same original scanner is used for any other missing monthly geometry.
 if [[ $m == 1 ]]; then
  "$T/source_scan" "$S/n$m.bin" "$S/e$m.events" "$Q/month$mm.bin" "$T/dc$m"
 else
  if [[ ! -f "$S/dc$m.native" || ! -f "$S/dc$m.event" ]]; then
   "$T/source_scan" "$S/n$m.bin" "$S/e$m.events" "$Q/month$mm.bin" "$T/dc$m"
   cp "$T/dc$m.native" "$S/dc$m.native"; cp "$T/dc$m.event" "$S/dc$m.event"
  fi
 fi
 "$T/source_labels" "$S/n$m.bin" "$S/e$m.events" "$Q/month$mm.bin" "$T/path$m"
 "$T/dual_labels" "$S/n$m.bin" "$S/e$m.events" "$Q/month$mm.bin" "$T/dual$m"
done

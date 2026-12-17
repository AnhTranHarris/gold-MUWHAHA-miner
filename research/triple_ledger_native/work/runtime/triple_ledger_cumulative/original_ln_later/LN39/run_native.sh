#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
family=${1:?}; mode=${2:?}; threshold=${3:?}
for m in {01..09}; do
 /tmp/ln39/replay /tmp/ln35/month$m.bin /tmp/ln39/native_${family}_$m.bin ../LN36/results/portable "$family" "$mode" "$threshold"
 /tmp/ln36/ordinal_grade /tmp/ln35/month$m.bin /tmp/ln39/native_${family}_$m.bin /tmp/ln39/nativey_${family}_$m.bin
 echo "$m"
done

#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
for m in {01..09}; do
 for k in {1..6}; do
 /tmp/ln39/seek_test /tmp/ln35/month$m.bin /tmp/ln36/ord$m.bin /tmp/ln39/seek${k}_$m.bin "$k"
 /tmp/ln36/ordinal_grade /tmp/ln35/month$m.bin /tmp/ln39/seek${k}_$m.bin /tmp/ln39/seeky${k}_$m.bin
 done
 echo month=$m
done

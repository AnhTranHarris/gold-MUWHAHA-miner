#!/bin/bash
set -euo pipefail
m=$1; O=$(cd "$(dirname "$0")" && pwd); T=/tmp/aovl21; mkdir -p "$T"
if [ -e "$O/done$m" ]; then exit 0; fi
if [ ! -x "$T/duration" ]; then g++ -O3 -std=c++17 "$O/duration.cpp" -o "$T/duration"; fi
if [ ! -f "$T/m$m.x" ]; then "$T/duration" "/tmp/aovl17/m$m.rows" "/tmp/aovl16/raw/month$(printf '%02d' "$m").bin" "$T/m$m.x.tmp" > "$O/scan$m.csv"; mv "$T/m$m.x.tmp" "$T/m$m.x"; fi
python "$O/research.py" "$m"
rm "$T/m$m.x"

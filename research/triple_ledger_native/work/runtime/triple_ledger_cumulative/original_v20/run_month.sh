#!/bin/bash
set -euo pipefail
m=$1; O=$(cd "$(dirname "$0")" && pwd); T=/tmp/aovl20
if [[ -f "$O/done$m" ]]; then exit 0; fi
if [[ ! -s "$O/scan$m.csv" || ! -s "$T/m$m.2" ]]; then "$T/hazard" "/tmp/aovl17/m$m.rows" "/tmp/aovl16/raw/month$(printf %02d "$m").bin" "$T/m$m" > "$O/scan$m.tmp"; mv "$O/scan$m.tmp" "$O/scan$m.csv"; fi
python "$O/research.py" "$m"
rm -f "$T/m$m.0" "$T/m$m.1" "$T/m$m.2"
if ((m>2)); then old=$((m-2)); rm -f "$T/pred$old.npz" "$T/full$old.npz" "$T/train${old}_0.npz" "$T/train${old}_1.npz" "$T/train${old}_2.npz"; fi

#!/bin/bash
set -euo pipefail
m=$1; O=$(cd "$(dirname "$0")" && pwd); T=/tmp/aovl20
if [[ -f "$O/pass_done$m" ]]; then exit 0; fi
"$T/passage" "/tmp/aovl17/m$m.rows" "/tmp/aovl16/raw/month$(printf %02d "$m").bin" "$T/pass$m.bin" > "$O/passage_scan$m.tmp"; mv "$O/passage_scan$m.tmp" "$O/passage_scan$m.csv"
python "$O/passage.py" "$m"
rm -f "$T/pass$m.bin"
if ((m>2)); then old=$((m-2)); rm -f "$T/pass_train$old.npz" "$T/pass_pred$old.npz"; fi

#!/bin/bash
set -euo pipefail
m=$1
O=$(cd "$(dirname "$0")" && pwd); T=/tmp/aovl19
if [[ -f "$O/done$m" ]]; then echo "month $m already complete"; exit 0; fi
if [[ ! -s "$T/scan$m.log" || ! -s "$T/m$m.0" || ! -s "$T/m$m.1" || ! -s "$T/m$m.2" ]]; then "$T/stages" "/tmp/aovl17/m$m.rows" "/tmp/aovl16/raw/month$(printf %02d "$m").bin" "$T/m$m" > "$T/scan$m.tmp"; mv "$T/scan$m.tmp" "$T/scan$m.log"; fi
python "$O/research.py" "$m" > "$T/run$m.log" 2>&1
# Preserve current month and predecessor for calibration. Intermediate features can be regenerated from pinned raw source and C++ scanner.
if ((m>2)); then old=$((m-2)); rm -f "$T/m$old.0" "$T/m$old.1" "$T/m$old.2" "$T/scores$old.npz"; fi

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Uses existing LN35 transient cache, never builds or duplicates raw tick data itself.
export LN35_WORK=/tmp/ln35 LN36_WORK=/tmp/ln36
U="$LN35_WORK"; W="$LN36_WORK"; mkdir -p "$W"
for m in 01 02 03 04 05 06 07 08 09; do for f in month$m.bin rows$m.bin ref$m.csv pred$m.npy; do test -s "$U/$f"; done; done
for f in scan_profit portable regrade; do test -x "$U/$f"; done
./BUILD_NATIVE.sh "$W"
python - <<'PY'
from research import *
for m in range(1,10):np.memmap(U/f'rows{m:02}.bin',DT,'r')['t'].tofile(W/f'query{m:02}.bin')
PY
for m in 01 02 03 04 05 06 07 08 09; do "$W/scan" "$U/month$m.bin" "$W/query$m.bin" "$W/flow$m.bin"; done
python research.py fit score eval
./extra.sh
python event_policy.py fit score eval
python qa.py
TH=$(python -c 'import json;print(json.load(open("results/settings.json"))["confirmed_1x"]["threshold"])')
for m in 01 02 03 04 05 06 07 08 09; do "$W/ordinal" "$U/month$m.bin" "$W/ord$m.bin" results/portable confirmed "$TH"; "$W/ordinal_grade" "$U/month$m.bin" "$W/ord$m.bin" "$W/ordy$m.bin"; done
python ordinal_summary.py
python regrade_all.py

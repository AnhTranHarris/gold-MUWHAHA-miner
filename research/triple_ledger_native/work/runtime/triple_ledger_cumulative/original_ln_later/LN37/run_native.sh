#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
th=$(python -c 'import json;print(json.load(open("results/settings.json"))["rule"]["threshold"])')
for m in {01..09}; do echo "$m"; /tmp/ln37/replay /tmp/ln35/month$m.bin /tmp/ln37/ord$m.bin ../LN36/results/portable results/portable 0 1 "$th"; /tmp/ln37/grade /tmp/ln35/month$m.bin /tmp/ln37/ord$m.bin /tmp/ln37/ordy$m.bin; done
python grade_native.py

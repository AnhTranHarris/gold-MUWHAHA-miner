#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
# Reuse verified LN35/LN36/LN37 caches; consult their archived reproduction scripts if missing.
./BUILD_NATIVE.sh
python forensic.py prepare
for m in {01..09}; do /tmp/ln38/scan /tmp/ln35/month$m.bin /tmp/ln38/idx$m.bin /tmp/ln38/fx$m.bin /tmp/ln38/fy$m.bin; done
python forensic.py analyze
python conditional_forensics.py
python cost_forensics.py
./run_scan.sh
python develop.py fit score eval
python conditional.py
python cost.py
python portable.py
python qa.py
./run_native.sh
python grade_native.py

#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
# Requires exact LN36 source next to LN37, and LN35/LN36 transient caches
# produced by their archived reproduction instructions. Do not copy/rebuild raw quotes unnecessarily.
./BUILD_NATIVE.sh /tmp/ln37
python source_pins.py
bash run_scan.sh
python develop.py fit score eval
python portable.py
python qa.py
python reliability.py
bash run_native.sh
python follow.py
python follow_qa.py
python regrade.py

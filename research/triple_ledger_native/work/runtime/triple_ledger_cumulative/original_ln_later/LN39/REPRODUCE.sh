#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p /tmp/ln39
# Existing exact quote and feature caches are required. Reuse pinned LN35, LN36, LN37, LN38
# reproduction scripts if transient caches were removed. Do not duplicate raw sources.
for src in scan timing_forensic seek_test replay; do g++ -O3 -std=c++17 -Wall -Wextra -Werror "$src.cpp" -o "/tmp/ln39/$src"; done
python source_qa.py
python quote_fields.py
./scan.sh
python forensic39.py
python develop39.py rules
python develop39.py ridge
python qa39.py
for m in {01..09}; do /tmp/ln39/timing_forensic /tmp/ln35/month$m.bin /tmp/ln36/ord$m.bin /tmp/ln39/timef$m.bin; done
python timing_forensic.py
./seek.sh
python seek_grade.py
python normalize39.py
./run_native.sh context 3 -0.13872528076171875
python grade_native.py
python fixed_direction.py

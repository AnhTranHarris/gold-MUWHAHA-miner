#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Original source, pinned real quote files, and original V11 archive must be mounted at paths in range05_callbacks.py and test_range05_frozen.py.
HGAOVL_RESEARCH_FLAGS=-DHGAOVL_RESEARCH_SOURCE_REPLAY bash build_range05.sh
AOVL_V2_SOURCE="$PWD/original_v2" python -u focused_range05.py r1
python -u test_range05_frozen.py 1 2 3
# Check receipt status; ARCHIVE_DISCREPANCY is a failed full-policy acceptance gate.
python - <<'PY'
import json
r=json.load(open('range05_frozen_receipt_123.json'))
assert r['status']=='PASS_NATIVE_FORMULAS',r
PY

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python - <<'PY'
from pathlib import Path
s=Path('original_hft/HFT09/peak.cpp').read_text();a='return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;';assert s.count(a)==1
Path('hft09_peak_loss.cpp').write_text(s.replace(a,'return -(s?q[f].b-q[j].a-2:q[j].b-q[f].a-2);'))
PY
g++ -O3 -std=gnu++17 -shared -fPIC hft09_peak_loss.cpp -o hft09_peak_loss.so

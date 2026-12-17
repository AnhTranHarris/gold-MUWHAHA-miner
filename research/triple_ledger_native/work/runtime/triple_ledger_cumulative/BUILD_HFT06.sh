#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python - <<'PY'
from pathlib import Path
s=Path('original_hft/HFT06/arrival.cpp').read_text();m='return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;';assert s.count(m)==1
Path('hft06_loss.cpp').write_text(s.replace(m,'return -(s?q[f].b-q[j].a-2:q[j].b-q[f].a-2);'))
PY
g++ -O3 -std=c++17 -shared -fPIC original_hft/HFT06/arrival.cpp -o hft06_original.so
g++ -O3 -std=c++17 -shared -fPIC hft06_loss.cpp -o hft06_loss.so
g++ -O3 -std=c++17 -shared -fPIC original_hft/HFT06/progress.cpp -o hft06_progress.so

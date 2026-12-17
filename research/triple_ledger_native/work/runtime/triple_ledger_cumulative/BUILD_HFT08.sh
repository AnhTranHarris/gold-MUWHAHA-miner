#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python - <<'PY'
from pathlib import Path
for v in ('hierarchy','progression'):
 s=(Path('original_hft/HFT08')/(v+'.cpp')).read_text();m='return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;';assert s.count(m)==1
 Path('hft08_'+v+'_loss.cpp').write_text(s.replace(m,'return -(s?q[f].b-q[j].a-2:q[j].b-q[f].a-2);'))
PY
for v in hierarchy progression; do
 g++ -O3 -std=c++17 -shared -fPIC original_hft/HFT08/"$v.cpp" -o "hft08_${v}_original.so"
 g++ -O3 -std=c++17 -shared -fPIC "hft08_${v}_loss.cpp" -o "hft08_${v}_loss.so"
done

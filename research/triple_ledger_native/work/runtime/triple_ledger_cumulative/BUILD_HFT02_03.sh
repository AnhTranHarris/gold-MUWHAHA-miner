#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
for a in teacher target memory handoff; do g++ -O3 -std=c++17 -shared -fPIC original_hft/HFT02/$a.cpp -o hft02_${a}_original.so; done
for a in action contracts; do g++ -O3 -std=c++17 -shared -fPIC original_hft/HFT03/$a.cpp -o hft03_${a}_original.so; done
python - <<'PY'
from pathlib import Path
p=Path('original_hft/HFT02/target.cpp').read_text();a='return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;';assert p.count(a)==1
Path('hft02_loss_target.cpp').write_text(p.replace(a,'return -(s?q[f].b-q[j].a-2:q[j].b-q[f].a-2);'))
p=Path('original_hft/HFT02/handoff.cpp').read_text();assert p.count('#include "target.cpp"')==1
Path('hft02_loss_handoff.cpp').write_text(p.replace('#include "target.cpp"','#include "hft02_loss_target.cpp"'))
p=Path('original_hft/HFT01/native.cpp').read_text();assert p.count(a)==1
Path('hft01_loss_observer.cpp').write_text(p.replace(a,'return -(s?q[f].b-q[j].a-2:q[j].b-q[f].a-2);'))
p=Path('original_hft/HFT03/contracts.cpp').read_text();a='#include "../HFT02/target.cpp"';assert p.count(a)==1
Path('hft03_loss_contracts.cpp').write_text(p.replace(a,'#include "hft02_loss_target.cpp"'))
PY
for a in hft02_loss_target hft02_loss_handoff hft01_loss_observer hft03_loss_contracts; do g++ -O3 -std=c++17 -shared -fPIC $a.cpp -o $a.so; done

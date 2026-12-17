#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python - <<'PY'
from pathlib import Path
for name,src in [('hft04_base','HFT04/exit.cpp'),('hft04_early','HFT04/early/exit.cpp'),('hft04_window','HFT04/window/exit.cpp'),('hft05_timer','HFT05/engine.cpp')]:
 p=Path('original_hft')/src;s=p.read_text();mark='return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;';assert s.count(mark)==1
 Path(name+'_loss.cpp').write_text(s.replace(mark,'return -(s?q[f].b-q[j].a-2:q[j].b-q[f].a-2);'))
PY
for pair in 'hft04_base HFT04/exit.cpp' 'hft04_early HFT04/early/exit.cpp' 'hft04_window HFT04/window/exit.cpp' 'hft05_timer HFT05/engine.cpp'; do
 read -r a p <<< "$pair";g++ -O3 -std=c++17 -shared -fPIC original_hft/"$p" -o "${a}_original.so";g++ -O3 -std=c++17 -shared -fPIC "${a}_loss.cpp" -o "${a}_loss.so"
done

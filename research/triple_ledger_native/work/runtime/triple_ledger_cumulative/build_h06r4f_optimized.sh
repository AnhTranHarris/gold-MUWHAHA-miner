#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python - <<'PY'
from pathlib import Path
import subprocess
s=Path('build_h06r4r_event_engine.sh').read_text()
s=s.replace('python add_h06r4r_event_engine.py "$scratch/engine.cpp"','\n'.join(f'python add_h06r4{k}_{name}_engine.py "$scratch/engine.cpp"' for k,name in [('r','event'),('t','fill'),('u','contract'),('w','memory'),('n','hypothesis'),('b','hazard'),('d','surface'),('e','atlas'),('f','sequence')]))
s=s.replace('mv "$scratch/engine.so" engine_aovl_h06r4r_event.so','grep " T hg_h06r4e_bind$" "$scratch/symbols"\ngrep " T hg_h06r4e_count$" "$scratch/symbols"\ngrep " T hg_h06r4f_enable$" "$scratch/symbols"\ngrep " T hg_h06r4f_copy$" "$scratch/symbols"\nmv "$scratch/engine.so" engine_aovl_h06r4f_optimized.so').replace('cd "$(dirname "$0")"','')
s=s.replace('g++ -O2 -std=c++17','g++ -O1 -std=c++17 -fno-inline-functions -fno-ipa-cp')
subprocess.run(['bash','-s'],input=s,text=True,check=True)
PY

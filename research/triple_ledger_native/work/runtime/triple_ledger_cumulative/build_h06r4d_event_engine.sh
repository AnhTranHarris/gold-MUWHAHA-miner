#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python - <<'PY'
from pathlib import Path
import subprocess
s=Path('build_h06r4r_event_engine.sh').read_text()
s=s.replace('python add_h06r4r_event_engine.py "$scratch/engine.cpp"','\n'.join(f'python add_h06r4{k}_{name}_engine.py "$scratch/engine.cpp"' for k,name in [('r','event'),('t','fill'),('u','contract'),('w','memory'),('n','hypothesis'),('b','hazard'),('d','surface')]))
s=s.replace('mv "$scratch/engine.so" engine_aovl_h06r4r_event.so','grep " T hg_h06r4b_bind$" "$scratch/symbols"\ngrep " T hg_h06r4b_count$" "$scratch/symbols"\nmv "$scratch/engine.so" engine_aovl_h06r4d_event.so')
s=s.replace('cd "$(dirname "$0")"','')
subprocess.run(['bash','-s'],input=s,text=True,check=True)
PY

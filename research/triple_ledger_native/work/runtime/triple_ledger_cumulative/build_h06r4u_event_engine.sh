#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python - <<'PY'
from pathlib import Path
import subprocess
s=Path('build_h06r4r_event_engine.sh').read_text()
s=s.replace('python add_h06r4r_event_engine.py "$scratch/engine.cpp"','python add_h06r4r_event_engine.py "$scratch/engine.cpp"\npython add_h06r4t_fill_engine.py "$scratch/engine.cpp"\npython add_h06r4u_contract_engine.py "$scratch/engine.cpp"')
s=s.replace('mv "$scratch/engine.so" engine_aovl_h06r4r_event.so','grep " T hg_h06r4t_fill_bind$" "$scratch/symbols"\ngrep " T hg_h06r4u_bind$" "$scratch/symbols"\ngrep " T hg_h06r4u_count$" "$scratch/symbols"\nmv "$scratch/engine.so" engine_aovl_h06r4u_event.so')
s=s.replace('cd "$(dirname "$0")"','')
subprocess.run(['bash','-s'],input=s,text=True,check=True)
PY

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
# Requires extracted H04 sibling, H01/H03 siblings, ENTRY_FREEZE, sealed predecessor ZIPs, original aligned sources, raw cache as described in ENTRY_FREEZE recovery contract.
python verify.py
g++ -O3 -std=c++17 -shared -fPIC engine.cpp -o engine.so
g++ -O3 -std=c++17 -shared -fPIC atlas.cpp -o atlas.so
for m in $(seq 1 9); do
  if [[ -f completed_$m.json ]]; then
    python - "$m" <<'PY'
import sys,json,hashlib
for f,h in json.load(open(f'completed_{sys.argv[1]}.json')).items():assert hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()==h,f
PY
  else python research.py "$m"; fi
  python atlas.py "$m"
  python independent.py "$m"
done
python summarize.py

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python verify.py
(cd .. && sha256sum -c HybridGate_ENTRY_FREEZE_V21_20261128/ORIGINAL_LOGGER_FILES.sha256)
g++ -O3 -std=c++17 -shared -fPIC scan.cpp -o scan.so
g++ -O3 -std=c++17 -shared -fPIC memory.cpp -o memory.so
for m in $(seq 1 9); do
 for mode in main memory; do
  marker=completed_$m.json; script=research.py
  if [[ $mode == memory ]]; then marker=memory_completed_$m.json; script=memory_replay.py; fi
  if [[ -f $marker ]]; then
   python - "$marker" <<'PY'
import sys,json,hashlib
for p,h in json.load(open(sys.argv[1])).items(): assert hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()==h,p
PY
  else python "$script" "$m"; fi
 done
 python independent.py "$m"
done
python summarize.py

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
# Restore original archive files and frozen loader/raw paths as documented in README.
python verify_inputs.py
g++ -std=c++17 -O3 -shared -fPIC engine.cpp -o engine.so
g++ -std=c++17 -O3 -shared -fPIC micro.cpp -o micro.so
for m in {1..9}; do
 for stage in research micro; do
  if [[ "$stage" == research ]]; then receipt="completed_${m}.json"; else receipt="micro_completed_${m}.json"; fi
  if [[ "${REBUILD:-0}" == 1 ]] || ! python - "$receipt" <<'PY'
import hashlib,json,sys
try:
 a=json.load(open(sys.argv[1])); a=a.get('sha256',a)
 assert all(hashlib.file_digest(open(k,'rb'),'sha256').hexdigest()==h for k,h in a.items())
except Exception: sys.exit(1)
PY
  then python -u "$stage.py" "$m"; fi
 done
done
python summarize.py
python verify_outputs.py

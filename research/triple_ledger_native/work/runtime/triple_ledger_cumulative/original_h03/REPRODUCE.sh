#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Keep raw monthly files and sibling entry freeze/H01 source directories exactly pinned.
# Restore original aligned source ZIPs from ENTRY_SOURCE_VAULT_P01 if absent.
export RAW_DIR="${RAW_DIR:-/tmp/aovl16/raw}"
export OPENBLAS_NUM_THREADS=1
python - <<'PY'
import hashlib,json,os,pathlib
D=pathlib.Path.cwd();B=D.parent
for r in json.loads((D/'dependencies.json').read_text()):
 p=B/r['archive'] if 'archive' in r else pathlib.Path(os.environ['RAW_DIR'])/pathlib.Path(r['name']).name
 assert hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()==r.get('sha256',r.get('hash')),p
print('Source archives and raw dependencies verified')
PY
for k in engine refine forensic; do g++ -std=c++17 -O3 -DNDEBUG -shared -fPIC "$k.cpp" -o "$k.so"; done
# Default resumes from verified finished checkpoints. Set REBUILD=1 for deliberate full replay.
for m in {1..9}; do
 if [[ "${REBUILD:-0}" == 1 ]] || ! python - "$m" <<'PY'
import sys,json,hashlib,pathlib
try:
 p=pathlib.Path('completed_'+sys.argv[1]+'.json'); d=json.loads(p.read_text())['sha256'];assert all(hashlib.file_digest(open(k,'rb'),'sha256').hexdigest()==v for k,v in d.items())
except Exception:sys.exit(1)
PY
 then python -u run.py "$m"; fi
done
for m in {1..9}; do
 if [[ "${REBUILD:-0}" == 1 ]] || ! python - "$m" <<'PY'
import sys,json,hashlib,pathlib
try:
 p=pathlib.Path('refine_qa_'+sys.argv[1]+'.json'); d=json.loads(p.read_text())['hashes'];assert all(hashlib.file_digest(open(k,'rb'),'sha256').hexdigest()==v for k,v in d.items())
except Exception:sys.exit(1)
PY
 then python -u refine.py "$m"; fi
done
for m in {1..9}; do
 if [[ "${REBUILD:-0}" == 1 ]] || [[ ! -f "forensic_qa_$m.csv" || ! -f "forensic_$m.csv" || ! -f "ceiling_$m.csv" ]]; then python -u forensic.py "$m"; fi
done
python summarize.py
python verify.py

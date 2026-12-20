#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
RAW=$(realpath "${1:?original pinned monthNN.bin directory}")
BASE=$(realpath "${2:?prior native R123 research checkpoint directory}")
mkdir -p results/fit results/replay results/qc
python - "$RAW" <<'PY'
import pathlib,hashlib,sys,json
p=pathlib.Path(sys.argv[1]);x=json.load(open('tape_pins.json'))
for k,v in x.items():
 q=p/f'month{int(k):02}.bin';assert q.stat().st_size==16*v['quotes'];assert hashlib.file_digest(q.open('rb'),'sha256').hexdigest()==v['sha256'],q
PY
c++ -std=c++20 -O3 -DNDEBUG -march=native reciprocal.cpp -o reciprocal
if [[ "${3:-}" == --refit ]]; then
 for m in 1 2 6 7; do OPENBLAS_NUM_THREADS=2 python fit.py --stat "$m" --raw "$RAW"; done
 OPENBLAS_NUM_THREADS=2 python fit.py --fit 1 --name own_jan.bin --cutoff 1769904000000
 OPENBLAS_NUM_THREADS=2 python fit.py --fit 1 2 --name own_janfeb.bin --cutoff 1772323200000
 OPENBLAS_NUM_THREADS=2 python fit.py --fit 1 2 6 --name own_janfebjun.bin --cutoff 1782864000000
 OPENBLAS_NUM_THREADS=2 python fit.py --fit 1 2 6 7 --name own_four.bin --cutoff 1785542400000
fi
bash run_research.sh "$RAW" "$BASE"

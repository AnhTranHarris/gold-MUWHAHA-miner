#!/usr/bin/env bash
# Offline research only; never an EA or order-routing path.
set -euo pipefail
cd "$(dirname "$0")"
RAW=$(realpath "${1:?path to existing pinned month01.bin through month09.bin}")
BANK=$(realpath "${2:-original_models}")
python - "$RAW" <<'PY'
import sys,pathlib,hashlib,json
p=pathlib.Path(sys.argv[1]);pins=json.load(open('tape_pins.json'))
for m,k in pins.items():
 f=p/f'month{int(m):02}.bin';assert f.stat().st_size==k['quotes']*16
 with f.open('rb') as s: assert hashlib.file_digest(s,'sha256').hexdigest()==k['sha256'],f
PY
mkdir -p results/full results/calibrated
c++ -std=c++20 -O3 -DNDEBUG -march=native directional.cpp -o directional
if [[ "${3:-}" == --refit ]]; then
  for m in 1 2 6 7; do OPENBLAS_NUM_THREADS=2 python train.py --stats "$m" --raw "$RAW"; done
  OPENBLAS_NUM_THREADS=2 python train.py --fit 1 --name jan.bin
  OPENBLAS_NUM_THREADS=2 python train.py --fit 1 2 --name janfeb.bin
  OPENBLAS_NUM_THREADS=2 python train.py --fit 1 2 6 7 --name four.bin
  python cooperate.py
fi
for m in 01 02 03 04 05 06 07 08 09; do
  model=janfeb.bin; eligible=0
  [[ "$m" == 01 || "$m" == 02 ]] && model=jan.bin
  [[ "$m" == 06 || "$m" == 07 || "$m" == 08 || "$m" == 09 ]] && eligible=1
  [[ "$m" == 08 || "$m" == 09 ]] && model=four.bin
  TL_CALIBRATED=0 ./directional replay "$RAW/month$m.bin" "$model" "$BANK" "results/full/m$m" "$eligible"
done
for m in 08 09; do TL_CALIBRATED=1 ./directional replay "$RAW/month$m.bin" four.bin "$BANK" "results/calibrated/m$m" 1; done

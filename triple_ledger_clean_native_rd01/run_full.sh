#!/usr/bin/env bash
# Run the final redesign, not the protected inherited implementation.
set -euo pipefail
cd "$(dirname "$0")"
RAW="${1:?directory containing the nine pinned monthNN.bin tapes}"
mkdir -p data results/full
g++ -std=c++20 -O3 -DNDEBUG -march=native engine.cpp -o engine
if [[ "${2:-}" == "--refit" ]]; then
  for m in 01 02 06 07; do ./engine extract "$RAW/month$m.bin" "data/m$m" >"results/extract3_m$m.json"; done
  OPENBLAS_NUM_THREADS=3 python fit.py --months 01 02 --output model3_janfeb.bin
  OPENBLAS_NUM_THREADS=3 python fit.py --months 01 02 06 07 --output model3_four.bin
  OPENBLAS_NUM_THREADS=1 python fitforest.py --months 01 02 --output model3_janfeb.bin.forest
  OPENBLAS_NUM_THREADS=1 python fitforest.py --months 01 02 06 07 --output model3_four.bin.forest
fi
for m in 01 02 03 04 05 06 07 08 09; do
 model=model3_janfeb.bin
 [[ "$m" == 08 || "$m" == 09 ]] && model=model3_four.bin
 ./engine replay "$RAW/month$m.bin" "$model" "results/full/m$m" 999999999 0.0 0.15 >"results/full/m$m.json"
done

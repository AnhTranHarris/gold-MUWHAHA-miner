#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
RAW=$(realpath "${1:-../runtime/tl_range05_scratch/raw}")
BASE=$(realpath "${2:-../tl_directional_native}")
export OPENBLAS_NUM_THREADS=2
mkdir -p results/replay
r(){ local m=$1 own=$2 base=$3 a=$4 meta=$5 train=$6 ins=$7; local r61="r61_m$m.bin"; [[ "$m" == 01 ]] && r61="-"; ./reciprocal replay "$RAW/month$m.bin" "$own" "$BASE/$base" "$BASE/original_models" r99_projection.bin "$r61" "$a" "$meta" "results/replay/m$m" "$train" "$ins"; echo "completed $m"; }
# Full January is fit-period grade only: no Actual/peer head fit based on future-trained bank.
r 01 own_jan.bin jan.bin - - 0 1 &
j=$!
# Feb frozen Jan models. Complete prior causal Actual/reciprocal evidence goes into later periods.
r 02 own_jan.bin jan.bin - - 1 0
python fit_recip.py feb 1772323200000 2
for m in 03 04 05; do (r "$m" own_janfeb.bin janfeb.bin actual_feb.bin meta_feb.bin 0 0) & done
r 06 own_janfeb.bin janfeb.bin actual_feb.bin meta_feb.bin 1 0
python fit_recip.py febjun 1782864000000 2 6
r 07 own_janfebjun.bin janfeb.bin actual_febjun.bin meta_febjun.bin 1 0
python fit_recip.py febjunjul 1785542400000 2 6 7
for m in 08 09; do (r "$m" own_four.bin four.bin actual_febjunjul.bin meta_febjunjul.bin 0 0) & done
wait

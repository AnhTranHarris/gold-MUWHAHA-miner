#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 AOVL_V2_SOURCE="${AOVL_V2_SOURCE:-$PWD/original_v2}"
# Requires parent pinned quotes and full original monthly R64 source union, reconstructed in V16.
# Original LN probe builders from prior checkpoint; generate independent source observations.
bash ln_build_scanners.sh
python - <<'PY'
import gzip,numpy as np
q=np.fromfile('quotes.bin',dtype=[('t','<i8'),('b','<i4'),('a','<i4')])
with gzip.open('ln_quotes.csv.gz','wt',compresslevel=1) as f:
 f.write('time,time_msc,bid,ask\n');np.savetxt(f,np.c_[q['t']//1000,q['t'],q['b']/100.,q['a']/100.],fmt=['%d','%d','%.2f','%.2f'],delimiter=',')
PY
A=original_ln/original/LN15_LN16
./ln15_probe ln_quotes.csv.gz score "$A/direct.txt" "$A/arrival.txt" "$A/direction.txt" "$A/formation.txt" "$A/barrier.txt" >ln15_score.bin
./ln16_probe ln_quotes.csv.gz score "$A/rolling_control.txt" "$A/fib_grid.txt" "$A/lattice.txt" "$A/lattice_only.txt" >ln16_score.bin
./ln_r1_original quotes.bin probe >ln_r1_probe.bin
g++ -O2 -shared -fPIC original_indicator/RANGE05/anticipate.cpp -o indicator_original_range05.so
HGAOVL_RESEARCH_FLAGS=-DHGAOVL_RESEARCH_SOURCE_REPLAY bash build_indicator.sh
cp engine_aovl.so engine_aovl_source_state_research.so
HGAOVL_RESEARCH_FLAGS='' bash build_indicator.sh
if nm -D engine_aovl.so | grep -E 'hg_e07_enable_research_policy|hg_aovl_v6_enable_source_state_replay'; then exit 1; fi
python focused_indicator.py r1
python test_indicator_frozen.py

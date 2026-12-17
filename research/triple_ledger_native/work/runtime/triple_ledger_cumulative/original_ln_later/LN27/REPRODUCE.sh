#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
# Requires prior verified LN_FULL_RECONSTRUCTION, LN_COOP and LN26 working directories,
# original ledger zips and LN26 readback zip. Run from a NEW sibling LN27 directory.
mkdir -p work results
export OPENBLAS_NUM_THREADS=1
for src in clock score context_score admit independent_grade; do
  exe=$src; [[ $src != independent_grade ]] || exe=grade
  g++ -O3 -march=native -std=c++17 -Wall -Wextra -Werror "$src.cpp" -o "work/$exe"
done
python - <<'PY'
import pandas as pd,numpy as np
for m in range(5,10):
 d=pd.read_csv(f'../LN26/results/full/full_best_{m:02}.csv.gz');np.savetxt(f'work/query{m:02}.txt',np.unique(d.decision_time_msc),fmt='%d')
PY
./extract.sh
python fit.py
./score.sh
python admission.py
python -c 'from contextual import train_ctx;train_ctx()'
seq 5 9 | xargs -P 2 -I{} python selective.py {}
python integrate.py
python qa.py

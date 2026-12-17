#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p results work
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
for p in score admit credit independent_grade; do
  bin=$p; [[ $p != independent_grade ]] || bin=grade
  g++ -O3 -std=c++17 -Wall -Wextra -Werror "$p.cpp" -o "work/$bin"
done
python research.py gatefit
python research.py gatescore
python research.py choose
python research.py deepfit
python research.py deepscore
python policy.py
python qa.py
python gate_compare.py
python refine.py fit
python refine.py score
python refine.py search
python novelty_gate.py fit
python novelty_gate.py score
python novelty_gate.py compare
python alternate.py
python alt_calibrate.py
python final_qa.py
python recal_qa.py
python execution_bridge.py credit_primary

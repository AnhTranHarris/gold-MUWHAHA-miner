#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Requires original pinned sibling source files and existing caches. No raw tick reconstruction.
mkdir -p work results
for x in fast fast_struct free_admit trajectory; do
  g++ -std=c++17 -O3 -Wall -Wextra -Werror "$x.cpp" -o "work/$x"
done
python qa.py inputs
python - <<'PY'
from qa import sha
from research import P,R
import json
for k,v in json.loads((R/'reused_cache_pins.json').read_text()).items():
    assert sha(P.parent/k)==v['sha256'],k
print('reused cache pins pass')
PY
python research.py prepare
python research.py fit a
python research.py fit b
python role.py fit
for m in $(seq 1 9); do python role.py score "$m" 1000; done
for n in a b c; do python research.py eval 1000 "$n"; done
python free_control.py
python sequence.py fit 5 6 7 8 9
for m in 5 6 7 8 9; do python sequence.py score "$m"; done
python sequence.py eval 5 6 7 8 9
python structural.py prepare
python structural.py fit
# Two-month rejection probe only; do not mistake for five-/nine-month qualification.
for m in 5 6; do python structural.py score "$m" 500; done
python research.py eval 500 d 5 6
python mil.py prepare
python mil.py train
for m in 5 6 7 8 9; do python mil.py score "$m"; done
python research.py eval 1000 m 5 6 7 8 9
python path_study.py
python near_path.py
python antecedent.py
python economic.py fit
for m in 5 6 7 8 9; do python economic.py score "$m"; done
python economic.py eval
python frontier.py
python calibration.py fit
for m in 5 6 7 8 9; do python calibration.py score "$m"; done
python calibration.py eval
python trajectory_rank.py fit
for m in 5 6 7 8 9; do python trajectory_rank.py score "$m"; done
python trajectory_rank.py eval
python shadow_state.py fit
for m in 5 6 7 8 9; do python shadow_state.py prepare "$m"; done
python shadow_state.py eval
python compare_equal.py
python diagnostics.py
python matched_path.py
python tolerance_study.py
python qa.py grade

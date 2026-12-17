#!/usr/bin/env bash
set -euo pipefail
P=$(realpath "$1"); O=$(realpath "$2"); W=$(realpath "$3")
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4
S=$(cd "$(dirname "$0")" && pwd)
python "$S/forensic.py" "$P" "$O" "$W"
python "$S/formula.py" "$P" "$O" "$W" fit
python "$S/formula.py" "$P" "$O" "$W" score
python "$S/evaluate.py" "$P" "$O" "$W"
python "$S/lifecycle.py" "$P" "$O" "$W"
python "$S/lifecycle_grade.py" "$P" "$O" "$W"
python "$S/qa.py" "$P" "$O" "$W"

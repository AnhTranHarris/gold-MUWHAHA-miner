#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export TL_INHERITED_RUNTIME="$(realpath "${1:?path to restored triple_ledger_cumulative}")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
c++ -O3 -std=c++17 -fPIC -shared -ffp-contract=off -I"$TL_INHERITED_RUNTIME" source_packet.cpp -o source_packet.so
python qc.py
python qc_advisers.py
python live_qc.py --variant reference --month 2 --offset 3000000 --n 12000
python live_qc.py --variant native --month 2 --offset 3000000 --n 12000
python live_qc.py --variant reference --month 9 --offset 5015135 --n 8000
python live_qc.py --variant native --month 9 --offset 5015135 --n 8000
python grade.py

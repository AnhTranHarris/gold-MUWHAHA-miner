#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Run in a new directory alongside LN_FULL_RECONSTRUCTION with the five verified month binaries, original targets and R1 proposal CSVs.
# The original frozen zip archives and R9 ledger zips must be in the parent dir; verify audit_source_hashes.json first.
# Never replace original source archives. No specialist fit occurs here.
for x in '15 16' '17 19' '20 21' '23 25'; do set -- $x; mkdir -p "$2"; unzip -n ../LN"$1"*.zip -d "$2" >/dev/null; done
python adapt.py
for x in '16 grid' '19 graph' '21 micro' '25 traj'; do set -- $x; (cd "$1"; g++ -O3 -march=native -fopenmp -std=c++17 "$2"_binary.cpp -o replay) & done
wait
./replay_all.sh
python adapter_qa.py
for m in 5 6 7 8 9; do python forensics.py "$m"; done
python forensics.py summary
# Default retains supplied cooperative fit and thresholds; explicit new calibration only with REFIT_ROUTER=1.
if [[ "${REFIT_ROUTER:-0}" == 1 ]]; then python router.py calibrate; fi
for m in 6 7 8 9; do python router.py "$m"; done
python router.py qa
python portable_qa.py
python finalize.py
# Reevaluate frozen phase variants without reselecting parameters.
python -c 'import json;from phase_challenger import O,evaluate;evaluate(json.loads((O/"phase_challenger_selected.json").read_text())["selected"])'

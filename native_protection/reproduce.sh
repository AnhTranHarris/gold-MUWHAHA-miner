#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
root="$(realpath "${1:?restored triple_ledger_cumulative root}")"
# Parent native cooperation, source packets, HFT bank and original frozen PLERCI
# assets must already be restored from the pinned predecessor checkpoint.
unset TL_CALIBRATED TL_STRESS_CAPITAL_CENTS
python pack.py "$root" 9
python pack_release.py "$root" 9
python build_parent.py "$root"
python build.py "$root"
c++ -O3 -std=c++20 -ffp-contract=off driver.cpp ../native_cooperation/h06_contracts_original.cpp -ldl -o driver
./run.sh "$root" 5015135 90000 active90k 4096 1
./run.sh "$root" 2504010 90000 alternate90k 4096 1
./run.sh "$root" 5015135 90000 repeat90k 317 1
for ext in pred orders actual_profit loss lifecycle account h06 r61 peer hft plerci trail release; do cmp active90k.$ext repeat90k.$ext; done
TL_STRESS_CAPITAL_CENTS=3500 ./run.sh "$root" 5015135 90000 stress90k 4096 1
python grade.py "$root"
python grade_release.py "$root"

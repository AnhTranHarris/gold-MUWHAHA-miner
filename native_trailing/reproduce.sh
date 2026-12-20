#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
root="$(realpath "${1:?restored triple_ledger_cumulative root}")"
unset TL_STRESS_CAPITAL_CENTS
printf '%s  %s\n' 9c73428c2a2b7132fd7275608c7c49e6a278c04d270e74b545cd274b2ae6c536 "$root/original_plerci/trail_trajectory_prior.bin" | sha256sum -c -
# Reuse the verified predecessor artifacts, including its unmodified HFT and
# PLERCI banks; no duplicated ticks and no fitted replacements.
python build.py "$root"
c++ -O3 -std=c++20 -ffp-contract=off driver.cpp ../native_cooperation/h06_contracts_original.cpp -ldl -o driver
./run.sh "$root" 5015135 90000 final90k 4096 1
./run.sh "$root" 2504010 90000 alternate90k 4096 1
./run.sh "$root" 5015135 90000 repeat90k 317 1
TL_STRESS_CAPITAL_CENTS=3500 ./run.sh "$root" 5015135 90000 stress90k 4096 1
TL_INHERITED_RUNTIME="$root" python live_source.py --tag final_live8k
TL_INHERITED_RUNTIME="$root" python live_source.py --offset 2504010 --chunk 407 --tag alternate_live8k
python grade.py "$root"

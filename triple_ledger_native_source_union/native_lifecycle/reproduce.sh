#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
root="$(realpath "${1:?restored original triple_ledger_cumulative}")"
unset TL_CALIBRATED
# Requires prior native cooperative checkpoint: frozen parent and R61 packet.
python pack.py "$root" 9
python derive_geometry.py "$root"
python build.py "$root"
c++ -O3 -std=c++20 -ffp-contract=off driver.cpp ../native_cooperation/h06_contracts_original.cpp -ldl -o driver
tape="$root/../tl_range05_scratch/raw/month09.bin"
for row in "8000 317 sep8k 5015135" "8000 29 sep8k_repeat 5015135" "90000 4096 sep90k 5015135" "90000 4096 alternate90k 2504010"; do
 read -r n chunk stem offset <<<"$row"
 ./driver "$tape" "$offset" "$n" "$root/engine_native_live_hft.so" ../native_execution/tl_directional_native/original_models ../native_execution/tl_directional_native/four.bin ../joined/projection.bin "$stem" "$chunk" ../tl_native_source_routes/source_packet.so ../tl_native_source_routes/compiled_bank.bin 9 hft_9.bin
done
python grade.py "$root"; python grade.py "$root" alternate
../native_cooperation/cooperative_driver "$tape" 2504010 90000 "$root/engine_native_event_stream.so" ../native_execution/tl_directional_native/original_models ../native_execution/tl_directional_native/four.bin ../joined/projection.bin alternate_parent 4096 ../tl_native_source_routes/source_packet.so ../tl_native_source_routes/compiled_bank.bin 9
cmp alternate_parent.pred alternate90k.pred
python - <<'PY'
import json
p='alternate_grade.json';z=json.load(open(p));z['source_decisions_exact']=z['candidates'];z['parent_comparison']=json.load(open('alternate_parent.json'));json.dump(z,open(p,'w'),indent=2)
PY

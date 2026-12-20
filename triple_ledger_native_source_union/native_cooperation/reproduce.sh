#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
root="$(realpath "${1:?restored triple_ledger_cumulative root}")"
unset TL_CALIBRATED
# Restore the prior native execution and R99/R61 packet checkpoints first.
# Reproduce the previous protected native execution receipts for exact comparison.
bash ../native_execution/reproduce.sh "$root"
python build_event_stream.py "$root"
c++ -O3 -std=c++20 -ffp-contract=off cooperative_driver.cpp h06_contracts_original.cpp -ldl -o cooperative_driver
c++ -O3 -std=c++20 -ffp-contract=off virtual_qc.cpp -o virtual_qc
c++ -O3 -std=c++20 -ffp-contract=off shared_qc.cpp -o shared_qc
c++ -O3 -std=c++20 -ffp-contract=off -fPIC -shared "$root/original_h06r_cycle4u_4x/H06R4U/contracts.cpp" -o h06_reference.so
tape="$root/../tl_range05_scratch/raw/month09.bin"
./virtual_qc "$tape" 5015135 90000 > virtual_grade.json
./shared_qc "$tape" 5015135 90000 > shared_grade.json
for task in "8000 317 sep8k" "8000 29 sep8k_repeat" "90000 4096 sep90k"; do
 read -r n chunk out <<<"$task"
 ./cooperative_driver "$tape" 5015135 "$n" "$root/engine_native_event_stream.so" ../native_execution/tl_directional_native/original_models ../native_execution/tl_directional_native/four.bin ../joined/projection.bin "$out" "$chunk" ../tl_native_source_routes/source_packet.so ../tl_native_source_routes/compiled_bank.bin 9
done
python grade.py "$tape"

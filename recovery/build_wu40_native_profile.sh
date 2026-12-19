#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
W="$PWD/work/lifecycle_population/warm_lifecycle"
test -s "$W/generated_wu40.cpp"
cp "$W/generated_wu40.cpp" "$W/generated_wu40_profile.cpp"
python "$W/patch_wu40_native_profile.py" "$W/generated_wu40_profile.cpp"
cd "$W/native_overlay_wu40"
P="$PWD/parent"; A="$PWD/addenda/advanced_sources/advisers"
g++ -O3 -march=native -fno-fast-math -ffp-contract=off -std=c++17 -I"$W/c42_overlay_wu40" -shared -fPIC -Wl,-Bsymbolic -DHGAOVL_PRETRAINING_TEACHER -DHGAOVL_PRETRAINING_LIFECYCLE -I"$PWD" -I"$P/dual" -I"$P/third_ledger" -I"$P/c43/native_headers" -I"$P/cooperative_learning" -I"$P/route_connection" -I"$P/advanced_sources" -I"$A/native_passage_structural_policy_connection" -I"$A/received_lifecycle_connection_20261210" "$W/generated_wu40_profile.cpp" sequence_received.cpp e07_features.o e07_geometry.o e07_tail.o indicator_range05.o -L"$PWD" -l:transition_received.so -l:v6_geometry.so -l:v6_policy.so -l:v7_geometry.so -l:v7_policy.so -l:v8_scan.so -l:v8_router.so -l:v8_experts.so -l:v9_scan.so -l:v10_scan.so -l:v11_scan.so -Wl,-rpath,'$ORIGIN' -o "$W/engine_wu40_native_profile.so" -lz -lcrypto

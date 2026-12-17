#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
P="$PWD/parent"; A="$PWD/addenda/advanced_sources/advisers"
g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic v9_scan.cpp -o v9_scan.so
g++ -O2 -std=c++17 v9_scan_original.cpp -o v9_scan_original
g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic v10_scan.cpp -o v10_scan.so
g++ -O2 -std=c++17 v10_scan_original.cpp -o v10_scan_original
g++ -O2 -std=c++17 v10_cont_original.cpp -o v10_cont_original
g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic original_v10/router.cpp -o v10_router.so
g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic v11_scan.cpp -o v11_scan.so
g++ -O2 -std=c++17 v11_scan_original.cpp -o v11_scan_original
g++ -O2 -std=c++17 v11_events_original.cpp -o v11_events_original
g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic original_v11/router.cpp -o v11_router.so
g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic -I"$PWD" -I"$P/dual" -I"$P/third_ledger" -I"$P/c43/native_headers" -I"$P/cooperative_learning" -I"$P/route_connection" -I"$P/advanced_sources" -I"$A/native_passage_structural_policy_connection" -I"$A/received_lifecycle_connection_20261210" engine_aovl.cpp sequence_received.cpp -L"$PWD" -l:transition_received.so -l:v6_geometry.so -l:v6_policy.so -l:v7_geometry.so -l:v7_policy.so -l:v8_scan.so -l:v8_router.so -l:v8_experts.so -l:v9_scan.so -l:v10_scan.so -l:v11_scan.so -Wl,-rpath,'$ORIGIN' -o engine_aovl.so

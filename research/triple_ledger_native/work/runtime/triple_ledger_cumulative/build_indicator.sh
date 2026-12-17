#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
P="$PWD/parent"; A="$PWD/addenda/advanced_sources/advisers"
g++ -O2 -std=c++17 -fPIC -Dextract=e07_extract -Dval=e07_val -c original_e07/E01/features.cpp -o e07_features.o
g++ -O2 -std=c++17 -fPIC -Dgeom=e07_geom -c original_e07/E07/geometry.cpp -o e07_geometry.o
g++ -O2 -std=c++17 -fPIC -Dtail=e07_tail -Dpnl=e07_pnl -c original_e07/E01/tail.cpp -o e07_tail.o
g++ -O2 -std=c++17 -fPIC -Dpath=range05_path -Dbilateral=range05_bilateral -Dbooks=range05_books -c original_indicator/RANGE05/anticipate.cpp -o indicator_range05.o
g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic ${HGAOVL_RESEARCH_FLAGS:-} -I"$PWD" -I"$P/dual" -I"$P/third_ledger" -I"$P/c43/native_headers" -I"$P/cooperative_learning" -I"$P/route_connection" -I"$P/advanced_sources" -I"$A/native_passage_structural_policy_connection" -I"$A/received_lifecycle_connection_20261210" engine_aovl.cpp sequence_received.cpp e07_features.o e07_geometry.o e07_tail.o indicator_range05.o -L"$PWD" -l:transition_received.so -l:v6_geometry.so -l:v6_policy.so -l:v7_geometry.so -l:v7_policy.so -l:v8_scan.so -l:v8_router.so -l:v8_experts.so -l:v9_scan.so -l:v10_scan.so -l:v11_scan.so -Wl,-rpath,'$ORIGIN' -o engine_aovl.so

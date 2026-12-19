#!/bin/bash
set -euo pipefail
W=$(cd "$(dirname "$0")" && pwd)
P="$W/native_overlay_wu52"
test -f "$P/wu52_deadline_calendar.hpp"
cd "$P"; A="$P/addenda/advanced_sources/advisers"; R="$P/parent"
# Reuse the exact generated engine body, changing only source-graph scheduler headers.
cp "$W/generated_wu40.cpp" "$W/generated_wu52.cpp"
cat >> "$W/generated_wu52.cpp" <<'CPP'
extern "C" int hg_wu52_calendar_stats(uint64_t*out){
 if(!out)return 0;
 for(int s=11;s<=19;s++){auto&c=tlcalendar::stats[s];int k=(s-11)*6;out[k]=c.original_visits;out[k+1]=c.due_visits;out[k+2]=c.pushes;out[k+3]=c.rebuilds;out[k+4]=c.frontiers;out[k+5]=c.verified;}
 return 1;
}
CPP
g++ -O3 -march=native -fno-fast-math -ffp-contract=off -std=c++17 -shared -fPIC -Wl,-Bsymbolic -DHGAOVL_PRETRAINING_TEACHER -DHGAOVL_PRETRAINING_LIFECYCLE -I"$W/c42_overlay_wu40" -I"$P" -I"$R/dual" -I"$R/third_ledger" -I"$R/c43/native_headers" -I"$R/cooperative_learning" -I"$R/route_connection" -I"$R/advanced_sources" -I"$A/native_passage_structural_policy_connection" -I"$A/received_lifecycle_connection_20261210" "$W/generated_wu52.cpp" sequence_received.cpp e07_features.o e07_geometry.o e07_tail.o indicator_range05.o -L"$P" -l:transition_received.so -l:v6_geometry.so -l:v6_policy.so -l:v7_geometry.so -l:v7_policy.so -l:v8_scan.so -l:v8_router.so -l:v8_experts.so -l:v9_scan.so -l:v10_scan.so -l:v11_scan.so -Wl,-rpath,'$ORIGIN' -lz -lcrypto -o "$W/engine_wu52_graph.so"

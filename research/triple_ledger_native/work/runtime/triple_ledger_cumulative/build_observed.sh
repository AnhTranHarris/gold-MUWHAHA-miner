#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
P="$PWD/parent"; A="$PWD/addenda/advanced_sources/advisers"
g++ -O2 -std=c++17 original_v15/topology.cpp -o v15_topology_original
g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic original_v15/router.cpp -o v15_router.so
g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic v6_policy.cpp -o v6_policy.so
g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic ${HGAOVL_RESEARCH_FLAGS:-} -I"$PWD" -I"$P/dual" -I"$P/third_ledger" -I"$P/c43/native_headers" -I"$P/cooperative_learning" -I"$P/route_connection" -I"$P/advanced_sources" -I"$A/native_passage_structural_policy_connection" -I"$A/received_lifecycle_connection_20261210" engine_aovl.cpp sequence_received.cpp -L"$PWD" -l:transition_received.so -l:v6_geometry.so -l:v6_policy.so -l:v7_geometry.so -l:v7_policy.so -l:v8_scan.so -l:v8_router.so -l:v8_experts.so -l:v9_scan.so -l:v10_scan.so -l:v11_scan.so -Wl,-rpath,'$ORIGIN' -o engine_aovl.so
g++ -O2 -std=c++17 -shared -fPIC v15_fixture_native.cpp -o v15_fixture_native.so
g++ -O2 -std=c++17 original_v16/scan.cpp -o v16_scan_original
g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic original_v16/competition.cpp -o v16_competition.so

g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic original_v17/engine.cpp -o v17_engine.so
g++ -O2 -std=c++17 original_v17/regime.cpp -o v17_regime_original
g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic v17_step.cpp -o v17_step.so
g++ -O2 -std=c++17 -shared -fPIC v18_memory.cpp -o v18_memory.so
g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic original_v18/cohort.cpp -o v18_cohort_original.so
g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic original_v18/probe.cpp -o v18_probe_original.so
g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic original_v18/engine.cpp -o v18_engine.so
g++ -O2 -std=c++17 original_v18/morphology.cpp -o v18_morph_original
g++ -O2 -std=c++17 original_v19/stages.cpp -o v19_stages_original
g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic original_v19/router.cpp -o v19_router.so
g++ -O2 -std=c++17 original_v20/hazard.cpp -o v20_hazard_original
g++ -O2 -std=c++17 original_v20/passage.cpp -o v20_passage_original
g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic original_v20/router.cpp -o v20_router.so
g++ -O2 -std=c++17 original_v21/duration.cpp -o v21_duration_original
g++ -O2 -std=c++17 original_v21/renewal.cpp -o v21_renewal_original
g++ -O2 -std=c++17 v21_state_original.cpp -o v21_state_original

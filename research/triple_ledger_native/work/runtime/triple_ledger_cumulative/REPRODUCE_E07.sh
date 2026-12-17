#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export AOVL_V2_SOURCE="${AOVL_V2_SOURCE:-$PWD/original_v2}"
# Requires exact pinned monthly raw files and archived V3 compact conditional schedules in sibling directories.
g++ -O2 -shared -fPIC original_e07/E01/features.cpp -o e07_original_features.so
g++ -O2 -shared -fPIC original_e07/E07/geometry.cpp -o e07_original_geometry.so
g++ -O2 -shared -fPIC original_e07/E07/stream_ledger.cpp -o e07_original_policy.so
HGAOVL_RESEARCH_FLAGS=-DHGAOVL_RESEARCH_SOURCE_REPLAY bash build_e07.sh
python test_e07_frozen.py
python e07_policy_test.py
python e07_policy_target_test.py
cp engine_aovl.so engine_aovl_source_state_research.so
HGAOVL_RESEARCH_FLAGS='' bash build_e07.sh
if nm -D engine_aovl.so | grep -E 'hg_e07_enable_research_policy|hg_aovl_v6_enable_source_state_replay'; then exit 1; fi
python focused_e07.py r1

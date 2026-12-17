#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export AOVL_V2_SOURCE="${AOVL_V2_SOURCE:-$PWD/original_v2}"
chmod +x v13_scan_original v14_scan_original v15_topology_original v17_regime_original
HGAOVL_RESEARCH_FLAGS=-DHGAOVL_RESEARCH_SOURCE_REPLAY bash build_v17.sh
python -u focused_v17.py v8
python -u test_v17_frozen_contract.py
cp engine_aovl.so engine_aovl_source_state_research.so
HGAOVL_RESEARCH_FLAGS='' bash build_v17.sh
if nm -D engine_aovl.so | grep -q hg_aovl_v6_enable_source_state_replay; then exit 1; fi

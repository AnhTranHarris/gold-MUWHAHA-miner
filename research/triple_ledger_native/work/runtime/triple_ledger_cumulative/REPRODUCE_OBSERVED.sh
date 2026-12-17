#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export AOVL_V2_SOURCE="${AOVL_V2_SOURCE:-$PWD/original_v2}"
HGAOVL_RESEARCH_FLAGS=-DHGAOVL_RESEARCH_SOURCE_REPLAY bash build_observed.sh
python -u focused_observed.py v8
python -u test_observed_frozen.py
cp engine_aovl.so engine_aovl_source_state_research.so
HGAOVL_RESEARCH_FLAGS='' bash build_observed.sh
if nm -D engine_aovl.so | grep -q hg_aovl_v6_enable_source_state_replay; then exit 1; fi

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
# Use original pinned sources and the exact recorded quote prefix as documented in inherited README.
export AOVL_V2_SOURCE="${AOVL_V2_SOURCE:-$PWD/original_v2}"
HGAOVL_RESEARCH_FLAGS='' bash build_v16.sh
if nm -D engine_aovl.so | grep -q hg_aovl_v6_enable_source_state_replay; then exit 1; fi
cp engine_aovl.so engine_aovl_normal_reproduction.so
HGAOVL_RESEARCH_FLAGS=-DHGAOVL_RESEARCH_SOURCE_REPLAY bash build_v16.sh
V6_SOURCE_STATE_REPLAY=1 V16_NATIVE_UNION=1 python -u focused_v16.py v8
python verify_v16_source_state_parity.py
cp engine_aovl.so engine_aovl_source_state_research.so
mv engine_aovl_normal_reproduction.so engine_aovl.so

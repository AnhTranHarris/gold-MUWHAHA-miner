#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
HGAOVL_RESEARCH_FLAGS=-DHGAOVL_RESEARCH_SOURCE_REPLAY bash build_hft.sh
cp engine_aovl.so engine_aovl_source_state_research.so
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python test_trail_native.py 2
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python test_trail_native.py 3
env -u HGAOVL_RESEARCH_FLAGS bash build_hft.sh
if nm -D engine_aovl.so | grep -E ' T hg_trail_received_'; then exit 1; fi

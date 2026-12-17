#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
# Requires source-pinned February and March quote binaries in ../work_route/raw/.
HGAOVL_RESEARCH_FLAGS=-DHGAOVL_RESEARCH_SOURCE_REPLAY bash build_hft.sh
python test_hft_frozen.py
python focused_hft.py 2 3
python verify_hft.py
cp --remove-destination engine_aovl.so engine_aovl_source_state_research.so
env -u HGAOVL_RESEARCH_FLAGS bash build_hft.sh
if nm -D engine_aovl.so | grep -q 'hg_hft_lifecycle_enable'; then exit 1; fi

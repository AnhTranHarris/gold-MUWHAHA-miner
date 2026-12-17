#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Requires exact original archived quote bins in ../work_route/raw/month{02,03,04}.bin.
HGAOVL_RESEARCH_FLAGS=-DHGAOVL_RESEARCH_SOURCE_REPLAY bash build_hft.sh
cp engine_aovl.so engine_aovl_source_state_research.so
for m in 2 3 4; do python test_plerci_native.py "$m"; done
env -u HGAOVL_RESEARCH_FLAGS bash build_hft.sh
if nm -D engine_aovl.so | grep -q ' T hg_plerci_enable$'; then exit 1; fi

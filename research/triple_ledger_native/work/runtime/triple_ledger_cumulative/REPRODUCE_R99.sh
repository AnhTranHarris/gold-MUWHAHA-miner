#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 AOVL_V2_SOURCE="${AOVL_V2_SOURCE:-$PWD/original_v2}"
HGAOVL_RESEARCH_FLAGS=-DHGAOVL_RESEARCH_SOURCE_REPLAY bash build_r99.sh
python -u focused_r99.py v8
cp engine_aovl.so engine_aovl_source_state_research.so
HGAOVL_RESEARCH_FLAGS='' bash build_r99.sh
if nm -D engine_aovl.so | grep -q hg_aovl_v6_enable_source_state_replay; then exit 1; fi
# Optional full-corpus source checks. Restore all ten original quote archives first.
if [[ $# -gt 0 ]]; then
 bash r99_restore_quotes.sh "${2:-/mnt/data}" "$1"
 python -u r99_restore_prior.py "$1"
 python -u test_r99_frozen.py "$1"
 python -u r99_mode5_verify.py "$1/raw/month07.bin"
fi

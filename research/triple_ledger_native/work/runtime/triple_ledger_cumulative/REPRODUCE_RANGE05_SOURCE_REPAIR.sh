#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Original pinned raw files and V11 archive must already be restored at the paths used by tests.
python -u test_range05_archive_recovery.py ../tl_range05_scratch/raw 1 2 3 4 5 6 7 8 9
HGAOVL_RESEARCH_FLAGS=-DHGAOVL_RESEARCH_SOURCE_REPLAY bash build_hft.sh
cp engine_aovl.so engine_aovl_source_state_research.so
python -u test_range05_source_connection.py 2
python -u test_range05_source_connection.py 3
env -u HGAOVL_RESEARCH_FLAGS bash build_hft.sh
if nm -D engine_aovl.so | grep -q 'hg_range05_full_bind'; then echo 'Unexpected production research binding'; exit 1; fi

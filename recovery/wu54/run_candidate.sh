#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
W="$PWD/work/lifecycle_population/warm_lifecycle"
export TL_WU54_FRONTIER=1 TL_WU35_PARENT="$W/wu34_april45k"
export TL_COMPONENT_AT=41725 TL_LIFECYCLE_AT=41725 TL_DOWNSTREAM_AT=41725,41765
export TL_WU31_RETEST_PARENT=0 TL_WU37_BENCHMARK=1 TL_WU40_PROFILE=1
exec bash recovery/run_wu44_candidate.sh --received-tape "$PWD/recovery/wu31_received_m4.bin" --engineering-prefix 45000 "$@"

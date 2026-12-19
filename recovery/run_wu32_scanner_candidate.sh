#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_SCANNER_STATE=1
export TL_GRID_STATE=1
exec bash recovery/run_wu31_downstream_candidate.sh "$@"

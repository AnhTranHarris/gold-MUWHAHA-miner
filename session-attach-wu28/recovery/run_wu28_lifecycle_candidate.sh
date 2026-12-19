#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${TL_LIFECYCLE_AT:?Set natural committed lifecycle checkpoint frontiers containing an open position}"
export TL_LIFECYCLE_STATE=1
exec bash recovery/run_wu27_component_candidate.sh "$@"

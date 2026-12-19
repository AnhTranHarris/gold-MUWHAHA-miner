#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${TL_COMPONENT_AT:?Set a natural committed checkpoint frontier containing an open position}"
export TL_COMPONENT_STATE=1
exec bash recovery/run_wu26_received_candidate.sh "$@"

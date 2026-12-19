#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_WU39_FORECAST=1
exec bash recovery/run_wu39_candidate.sh "$@"

#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_WU39_NATIVE=1
exec bash recovery/run_wu38_speed_candidate.sh "$@"

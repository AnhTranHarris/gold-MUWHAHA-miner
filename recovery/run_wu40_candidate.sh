#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_WU40_BATCH=1
exec bash recovery/run_wu39_forecast_candidate.sh "$@"

#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_OBSERVER_STATE=1
exec bash recovery/run_wu32_scanner_candidate.sh "$@"

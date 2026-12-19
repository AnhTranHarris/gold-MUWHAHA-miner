#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_WU44_EVENT=1 TL_WU44_DIRECT=1
exec bash recovery/run_wu40_candidate.sh "$@"

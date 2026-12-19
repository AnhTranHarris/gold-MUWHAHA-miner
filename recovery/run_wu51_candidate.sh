#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_WU51_ENTRY_ROUTES=1
exec bash recovery/run_wu44_candidate.sh "$@"

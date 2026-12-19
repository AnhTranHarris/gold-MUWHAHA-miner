#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_DOWNSTREAM_STATE=1
exec bash recovery/run_wu30_storage_candidate.sh "$@"

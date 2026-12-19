#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_STORAGE_STATE=1
exec bash recovery/run_wu29_inference_candidate.sh "$@"

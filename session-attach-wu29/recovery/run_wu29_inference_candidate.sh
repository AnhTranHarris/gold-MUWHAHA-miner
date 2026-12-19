#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_INFERENCE_STATE=1
exec bash recovery/run_wu28_lifecycle_candidate.sh "$@"

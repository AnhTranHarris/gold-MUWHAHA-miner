#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_NATIVE_RECONSTRUCT=1
exec bash recovery/run_wu33_observer_candidate.sh "$@"

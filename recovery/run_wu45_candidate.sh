#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_WU45_MATH=1
exec bash recovery/run_wu44_candidate.sh "$@"

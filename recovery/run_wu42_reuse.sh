#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_WU42_REUSE=1
exec bash recovery/run_wu40_candidate.sh "$@"

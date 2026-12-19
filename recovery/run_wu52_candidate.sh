#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_WU52_GRAPH=1
exec bash recovery/run_wu44_candidate.sh "$@"

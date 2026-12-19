#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_WU46_BANK=1 TL_WU46_RESIDENT=0
exec bash recovery/run_wu44_candidate.sh "$@"

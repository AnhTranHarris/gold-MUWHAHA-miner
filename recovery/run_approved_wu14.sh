#!/bin/bash
# WU14 qualified native witness configuration over WU13.
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_WITNESS=1 TL_WITNESS_VERIFY=0 TL_WITNESS_BLOCKS=1
exec bash recovery/run_approved_wu13.sh "$@"

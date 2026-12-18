#!/bin/bash
# Research candidate. Select V16/witness independently—never implicitly promote.
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_GRID_INCREMENTAL=0 TL_MENU_PAYLOAD_REUSE=0 TL_GRID_VERIFY=0
export TL_V16_STATE_PACKET="${TL_V16_STATE_PACKET:-1}" TL_V16_STATE_VERIFY="${TL_V16_STATE_VERIFY:-0}" TL_GRID_WITNESS_ONLY="${TL_GRID_WITNESS_ONLY:-1}" TL_GRID_WITNESS_VERIFY="${TL_GRID_WITNESS_VERIFY:-0}"
exec bash recovery/run_approved_wu16.sh "$@"

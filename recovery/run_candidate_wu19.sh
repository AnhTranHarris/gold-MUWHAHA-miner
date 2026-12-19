#!/bin/bash
# Research candidate, not the approved engine unless repeatability gate passes.
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_GRID_INCREMENTAL=0 TL_GRID_VERIFY=0 TL_MENU_PAYLOAD_REUSE=0 TL_GRID_WITNESS_ONLY=0 TL_GRID_WITNESS_VERIFY=0 TL_V16_STATE_PACKET=0 TL_V16_STATE_VERIFY=0
export TL_DEP_NATIVE_PACKET=1 TL_DEP_DESTINATION="${TL_DEP_DESTINATION:-1}" TL_DEP_V21_RENEWAL="${TL_DEP_V21_RENEWAL:-1}" TL_DEP_PACKET_VERIFY="${TL_DEP_PACKET_VERIFY:-0}"
exec bash recovery/run_approved_wu16.sh "$@"

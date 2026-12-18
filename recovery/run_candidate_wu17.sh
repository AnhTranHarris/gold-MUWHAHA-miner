#!/bin/bash
# Research-only WU17 options; WU16 remains the approved control.
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_GRID_INCREMENTAL="${TL_GRID_INCREMENTAL:-1}" TL_GRID_VERIFY="${TL_GRID_VERIFY:-0}" TL_MENU_PAYLOAD_REUSE="${TL_MENU_PAYLOAD_REUSE:-1}"
exec bash recovery/run_approved_wu16.sh "$@"

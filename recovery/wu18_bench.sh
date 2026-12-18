#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
W=work/lifecycle_population/warm_lifecycle
name="$1"; base="${2:-wu18_control}"; v16="${3:-0}"; witness="${4:-0}"; verify="${5:-0}"; month="${6:-4}"; count="${7:-30000}"
export TL_GRID_INCREMENTAL=0 TL_MENU_PAYLOAD_REUSE=0 TL_GRID_VERIFY=0 TL_V16_STATE_PACKET="$v16" TL_V16_STATE_VERIFY="$verify" TL_GRID_WITNESS_ONLY="$witness" TL_GRID_WITNESS_VERIFY="$verify"
TIMEFORMAT="%R %U %S"
{ time bash recovery/run_approved_wu16.sh --month "$month" --engineering-prefix "$count" --out "$PWD/$W/$name" > "recovery/$name.log" 2>&1; } 2> "recovery/$name.time"
if [[ "$name" != "$base" ]]; then
    python "$W/compare_resident_hold.py" "$W/$base" "$W/$name" > "recovery/${name}_parity.log"
fi

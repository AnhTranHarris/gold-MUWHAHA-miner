#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
W=work/lifecycle_population/warm_lifecycle
name="$1"; base="${2:-wu19_control}"; native="${3:-0}"; direct="${4:-0}"; renewal="${5:-0}"; verify="${6:-0}"; month="${7:-4}"; count="${8:-30000}"
export TL_GRID_INCREMENTAL=0 TL_GRID_VERIFY=0 TL_MENU_PAYLOAD_REUSE=0 TL_GRID_WITNESS_ONLY=0 TL_GRID_WITNESS_VERIFY=0 TL_V16_STATE_PACKET=0 TL_V16_STATE_VERIFY=0
export TL_DEP_NATIVE_PACKET="$native" TL_DEP_DESTINATION="$direct" TL_DEP_V21_RENEWAL="$renewal" TL_DEP_PACKET_VERIFY="$verify"
TIMEFORMAT="%R %U %S"
{ time bash recovery/run_approved_wu16.sh --month "$month" --engineering-prefix "$count" --out "$PWD/$W/$name" > "recovery/$name.log" 2>&1; } 2> "recovery/$name.time"
if [[ "$name" != "$base" ]]; then
    python "$W/compare_resident_hold.py" "$W/$base" "$W/$name" > "recovery/${name}_parity.log"
fi

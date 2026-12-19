#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
W=work/lifecycle_population/warm_lifecycle
name="$1"; packet="$2"; codec="$3"; verify="${4:-0}"; count="${5:-45000}"
export TL_GRID_INCREMENTAL=0 TL_GRID_VERIFY=0 TL_MENU_PAYLOAD_REUSE=0 TL_GRID_WITNESS_ONLY=0 TL_GRID_WITNESS_VERIFY=0 TL_V16_STATE_PACKET=0 TL_V16_STATE_VERIFY=0
export TL_DEP_NATIVE_PACKET=0 TL_DEP_DESTINATION=0 TL_DEP_V21_RENEWAL=0 TL_DEP_PACKET_VERIFY=0
export TL_H06_PACKET="$packet" TL_WU21_CODEC="$codec" TL_H06_VERIFY="$verify" TL_WU21_CODEC_VERIFY="$verify"
TIMEFORMAT="%R %U %S"
{ time bash recovery/run_approved_wu16.sh --month 4 --engineering-prefix "$count" --out "$PWD/$W/$name" > "recovery/$name.log" 2>&1; } 2> "recovery/$name.time"

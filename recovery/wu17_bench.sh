#!/bin/bash
set -euo pipefail
W=work/lifecycle_population/warm_lifecycle
name="$1";month="${2:-4}";base="${3:-wu17_control}";enabled="${4:-0}";verify="${5:-0}"
export TL_GRID_INCREMENTAL="$enabled" TL_GRID_VERIFY="$verify" TL_MENU_PAYLOAD_REUSE="${6:-0}"
TIMEFORMAT="%R %U %S"; { time bash recovery/run_approved_wu16.sh --month "$month" --engineering-prefix 30000 --out "$PWD/$W/$name" > "recovery/$name.log" 2>&1; } 2> "recovery/$name.time"
if [[ "$name" != "$base" ]]; then
    compare=compare_resident_hold.py
    if [[ "$TL_MENU_PAYLOAD_REUSE" == 1 ]]; then compare=compare_shared_menus.py; fi
    python "$W/$compare" "$W/$base" "$W/$name" > "recovery/${name}_parity.log"
fi

#!/bin/bash
set -euo pipefail
export TL_STATE_REUSE=1 TL_FORMATION_REUSE=1 TL_COMPILED_REUSE=1 TL_JIT_TIMING=1 TL_V17_SCORE_REUSE=1 TL_COOPERATIVE_SCORE_REUSE=1 TL_REPORT_CODEC_REUSE=0 TL_FEATURE_PACKET_REUSE=0 TL_OBSERVER_SCHEDULE=0 TL_POINTER_TRANSPORT=0 TL_DEP_GROUPS=1 TL_DEP_VERIFY=0 TL_WITNESS=1 TL_WITNESS_VERIFY=0 TL_WITNESS_BLOCKS=1 TL_TRAJECTORY=0
export TL_RESIDENT_HOLD="${2:-0}" TL_RESIDENT_HOLD_NATIVE="${2:-0}" TL_RESIDENT_HOLD_VERIFY="${3:-0}"
name="$1"
bash recovery/wu05_run.sh "$name" 4 30000
if [[ "$name" != wu16_active_control ]]; then
W=work/lifecycle_population/warm_lifecycle
python "$W/compare_resident_hold.py" "$W/wu16_active_control" "$W/$name" > "recovery/${name}_parity.log"
fi

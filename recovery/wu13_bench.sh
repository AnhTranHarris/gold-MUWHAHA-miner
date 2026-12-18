#!/bin/bash
set -euo pipefail
export TL_STATE_REUSE=1 TL_FORMATION_REUSE=1 TL_COMPILED_REUSE=1 TL_JIT_TIMING=1 TL_V17_SCORE_REUSE=1 TL_COOPERATIVE_SCORE_REUSE=1 TL_REPORT_CODEC_REUSE=0 TL_FEATURE_PACKET_REUSE=0 TL_OBSERVER_SCHEDULE=0 TL_POINTER_TRANSPORT=0
export TL_DEP_GROUPS="${2:-1}" TL_DEP_VERIFY="${3:-0}"
name="$1"; base="${4:-wu13_control}"
bash recovery/wu05_run.sh "$name" 8 30000
if [[ "$name" != "$base" ]]; then
    W=work/lifecycle_population/warm_lifecycle
    python "$W/compare_state_reuse.py" "$W/$base" "$W/$name" > "recovery/${name}_parity.log"
fi

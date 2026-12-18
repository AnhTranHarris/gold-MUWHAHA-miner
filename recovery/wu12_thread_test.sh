#!/bin/bash
set -euo pipefail
export TL_STATE_REUSE=1 TL_FORMATION_REUSE=1 TL_COMPILED_REUSE=1 TL_JIT_TIMING=1 TL_V17_SCORE_REUSE=1 TL_COOPERATIVE_SCORE_REUSE=1
export TL_REPORT_CODEC_REUSE=0 TL_FEATURE_PACKET_REUSE=0 TL_OBSERVER_SCHEDULE=0 TL_POINTER_TRANSPORT=0
export TL_MATH_VERIFY=0
W=work/lifecycle_population/warm_lifecycle
# Reproduce each tested thread choice without changing the qualified control.
# NAME THREADS, or "repeat" for alternating control and four-thread candidate.
if [[ "$1" == repeat ]]; then
 TL_MATH_LOCAL=0 TL_MATH_V21=0 TL_MATH_V18=0 TL_MATH_EARLY_THREADS=0 bash recovery/wu05_run.sh wu12_control_repeat 8 30000
 TL_MATH_LOCAL=1 TL_MATH_V21=1 TL_MATH_V18=1 TL_MATH_EARLY_THREADS=4 bash recovery/wu05_run.sh wu12_threads4_repeat 8 30000
 for name in wu12_control_repeat wu12_threads4_repeat; do
  python "$W/compare_state_reuse.py" "$W/wu12_control" "$W/$name" > "recovery/${name}_parity.log"
 done
else
 TL_MATH_LOCAL=1 TL_MATH_V21=1 TL_MATH_V18=1 TL_MATH_EARLY_THREADS="$2" bash recovery/wu05_run.sh "$1" 8 30000
 python "$W/compare_state_reuse.py" "$W/wu12_control" "$W/$1" > "recovery/$1"_parity.log
fi

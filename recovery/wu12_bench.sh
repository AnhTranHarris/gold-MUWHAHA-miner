#!/bin/bash
set -euo pipefail
export TL_STATE_REUSE=1 TL_FORMATION_REUSE=1 TL_COMPILED_REUSE=1 TL_JIT_TIMING=1 TL_V17_SCORE_REUSE=1 TL_COOPERATIVE_SCORE_REUSE=1
export TL_REPORT_CODEC_REUSE=0 TL_FEATURE_PACKET_REUSE=0 TL_OBSERVER_SCHEDULE=0 TL_POINTER_TRANSPORT=0
export TL_MATH_VERIFY=0
W=work/lifecycle_population/warm_lifecycle
TL_MATH_LOCAL=1 TL_MATH_V21=1 TL_MATH_V18=1 bash recovery/wu05_run.sh wu12_candidate 8 30000
python "$W/compare_state_reuse.py" "$W/wu12_control" "$W/wu12_candidate" > recovery/wu12_candidate_parity.log
# Only spend two additional full runs if the initial speed gate clears both
# end-to-end and sustained post-initialization throughput.
if python - <<'PY'
import json
from pathlib import Path
def speed(name):
 logs=[json.loads(x) for x in Path('recovery',name+'.log').read_text().splitlines() if x.startswith('{"month"')]
 wall=float(Path('recovery',name+'.time').read_text().split()[0])
 return 30000/wall,29875/(logs[-1]['elapsed_s']-logs[0]['elapsed_s'])
c=speed('wu12_control');a=speed('wu12_candidate')
print('First gate:',c,a)
raise SystemExit(0 if all(x>y for x,y in zip(a,c)) else 1)
PY
then
 TL_MATH_LOCAL=0 TL_MATH_V21=0 TL_MATH_V18=0 bash recovery/wu05_run.sh wu12_control_repeat 8 30000
 TL_MATH_LOCAL=1 TL_MATH_V21=1 TL_MATH_V18=1 bash recovery/wu05_run.sh wu12_candidate_repeat 8 30000
 for name in wu12_control_repeat wu12_candidate_repeat; do
  python "$W/compare_state_reuse.py" "$W/wu12_control" "$W/$name" > "recovery/${name}_parity.log"
 done
fi

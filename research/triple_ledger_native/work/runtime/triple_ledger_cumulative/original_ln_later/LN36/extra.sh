#!/usr/bin/env bash
set -euo pipefail
W=/tmp/ln36; U=/tmp/ln35
for m in 01 02 03 04 05 06 07 08 09; do "$W/events" "$U/month$m.bin" "$W/event_raw$m.bin"; done
python - <<'PY'
import numpy as np
for m in range(1,10):
 w='/tmp/ln36/';e=np.fromfile(w+f'event_raw{m:02}.bin','i8');old=np.fromfile(w+f'query{m:02}.bin','i8');s=np.setdiff1d(e,old,assume_unique=True);s.tofile(w+f'event{m:02}.bin');print(m,len(e),len(s),flush=True)
PY
for m in 01 02 03 04 05 06 07 08 09; do "$U/scan_profit" "$U/month$m.bin" "$W/event_rows$m.bin" 9223372036854775807 "$W/event$m.bin"; "$W/scan" "$U/month$m.bin" "$W/event$m.bin" "$W/event_flow$m.bin"; done

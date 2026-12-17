#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Directory layout: LN35, LN36, LN41, LN42, LN43 and raw are siblings.
# Extract the four exact parents listed in parent_pins.json, and obtain original source chunks separately.
# If already available, use exact month01.bin..month09.bin in ../raw; do not recreate them.
if [[ ! -f ../raw/month01.bin || ! -f ../raw/month09.bin ]]; then
  echo 'Need original monthly binary files. See source_receipt.json. If necessary, use parent LN35 decoder on the ten original compressed REAL parts to create ../raw/*part*.bin, then run python split_source.py.' >&2
  exit 2
fi
python - <<'PY'
import json,pathlib,hashlib
for m,p in json.load(open('source_receipt.json')).items():
 f=pathlib.Path('../raw')/f'month{int(m):02}.bin'; assert f.stat().st_size==p['rows']*16;assert hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()==p['sha256']
PY
for s in scan event_sample event_replay envelope native_predict; do g++ -std=c++17 -O3 -Wall -Wextra -Werror "$s.cpp" -o "$s"; done
python prepare.py
python learn.py
python grade.py
python event_fit.py
printf '%02d\n' {1..9} | xargs -P 3 -I{} ./event_replay ../raw/month{}.bin ../raw/k{}.bin ../raw/evout{}.bin models
python event_grade.py
python direct.py
python direct_grade.py
python export.py 'recovery.txt'
python export.py 'extension.txt'
printf '%02d\n' {1..9} | xargs -P 3 -I{} ./envelope ../raw/month{}.bin ../raw/k{}.bin ../raw/env{}.bin models
python envelope_grade.py
python final_qa.py

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p /tmp/ln41
for m in {01..09}; do test -s /tmp/ln35/month$m.bin; test -s /tmp/ln35/ref$m.csv; test -s /tmp/ln40/native$m.bin; done
for f in /tmp/ln40/grade /tmp/ln35/portable /tmp/ln35/regrade; do test -x "$f"; done
g++ -O3 -std=c++17 -Wall -Wextra -Werror scan.cpp -o /tmp/ln41/scan
g++ -O3 -std=c++17 -Wall -Wextra -Werror broad_scan.cpp -o /tmp/ln41/broad_scan
g++ -O3 -std=c++17 -Wall -Wextra -Werror -I../LN36 replay.cpp -o /tmp/ln41/replay
python prepare.py
python forensic.py
python develop.py fit
python develop.py score
python develop.py run
printf '%s\n' {01..09} | xargs -P 4 -I{} /tmp/ln41/broad_scan /tmp/ln35/month{}.bin /tmp/ln41/broad{}.bin 12
python broad.py prepare
python broad.py forensics
python broad.py fit
python export.py
U=$(python -c 'import json;print(json.load(open("results/settings.json"))["clean_1.0"]["threshold"])')
printf '%s\n' {01..09} | xargs -P 4 -I{} /tmp/ln41/replay /tmp/ln35/month{}.bin /tmp/ln41/union_native{}.bin ../LN36/results/portable results/portable "$U" -1 union
printf '%s\n' {01..09} | xargs -P 4 -I{} /tmp/ln41/replay /tmp/ln35/month{}.bin /tmp/ln41/broad_score{}.bin results/portable all -0.15 -1 broad
python union_qa.py
python broad_eval.py
B=$(python -c 'import json;print(json.load(open("results/broad_settings.json"))["broad_1.0"]["threshold"])')
printf '%s\n' {01..09} | xargs -P 4 -I{} /tmp/ln41/replay /tmp/ln35/month{}.bin /tmp/ln41/broad_native{}.bin results/portable admit "$B" -1 broad
python broad_native_qa.py
python cooperate.py
python ledger_grade.py
python qa.py

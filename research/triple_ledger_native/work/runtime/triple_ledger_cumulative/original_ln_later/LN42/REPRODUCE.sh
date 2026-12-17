#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p /tmp/ln42 results
# Reuse exact previously recovered data and LN41 transient features. If absent,
# regenerate via existing LN35/LN40/LN41 recipes; do not rebuild otherwise.
for m in {01..09}; do test -s /tmp/ln35/month$m.bin; test -s /tmp/ln41/meta$m.npy; test -s /tmp/ln41/x$m.bin; test -s /tmp/ln41/y$m.bin; test -s /tmp/ln41/pred$m.npy; done
for n in hold_scan hold_replay event_replay entry_replay; do g++ -std=c++17 -O3 -Wall -Wextra -Werror -I../LN36 "$n.cpp" -o "/tmp/ln42/$n"; done
python entry_research.py
python export_early.py
T=$(python -c 'import json;print(json.load(open("results/entry_settings.json"))["early100"]["threshold"])'); export T
printf '%s\n' {01..09} | xargs -P 4 -I{} /tmp/ln42/entry_replay /tmp/ln35/month{}.bin /tmp/ln42/entry_native{}.bin ../LN36/results/portable ../LN41/results/portable/clean.forest results/early.forest "$T" 1.0
python entry_native_qa.py
python hold_research.py prepare
python hold_research.py train
python hold_research.py run
python native_qa.py
python event_grade.py
g++ -std=c++17 -O3 -Wall -Wextra -Werror prefix_qa.cpp -o /tmp/ln42/prefix_qa
for m in {01..09}; do /tmp/ln42/prefix_qa /tmp/ln35/month$m.bin /tmp/ln42/key$m.bin; done > results/prefix_qa.txt

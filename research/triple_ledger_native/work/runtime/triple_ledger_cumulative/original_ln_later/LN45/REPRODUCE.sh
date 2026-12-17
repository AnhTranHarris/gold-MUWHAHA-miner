#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Exact LN35, LN36, LN41, LN42, LN43 Clean, LN44 and raw must be sibling directories.
# Preserve the existing quote corpus. If raw/month*.bin is missing, restore via LN43 source receipt and original decoder; do not generate substitute ticks.
# LN_PARENT_ARCHIVES points to the folder of original parent ZIPs (default /mnt/data).
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3
python verify_source.py
for m in {01..09}; do [[ -s ../raw/month$m.bin ]]; done
# Recover only missing necessary derived parent caches. No previous models are fitted again.
missing=0
for m in {01..09}; do for f in k$m.bin y$m.bin map$m.npz; do [[ -s ../raw/$f ]] || missing=1; done; done
if [[ $missing == 1 ]]; then (cd ../LN43; g++ -std=c++17 -O3 -Wall -Wextra -Werror scan.cpp -o scan; python prepare.py); fi
missing=0
for m in {01..09}; do [[ -s ../raw/env$m.bin ]] || missing=1; done
if [[ $missing == 1 ]]; then (cd ../LN43; g++ -std=c++17 -O3 -Wall -Wextra -Werror envelope.cpp -o envelope; printf '%02d\n' {1..9} | xargs -P 3 -I{} ./envelope ../raw/month{}.bin ../raw/k{}.bin ../raw/env{}.bin models); fi
# Derive frozen proposal keys, not new entry proposals.
python - <<'PY'
import sys,pathlib,numpy as np
sys.path.insert(0,'../LN43')
from prepare import K
for m in range(1,10):
 k=np.fromfile(f'../raw/k{m:02}.bin',K);p=np.load(f'../raw/map{m:02}.npz');k[p['LN41']].tofile(f'../raw/actkeys{m:02}.bin')
PY
g++ -std=c++17 -O3 -Wall -Wextra -Werror ../LN44/entry44.cpp -o entry44
g++ -std=c++17 -O3 -Wall -Wextra -Werror ../LN43/native_predict.cpp -o ../LN43/native_predict
for s in sequence tape45 prefix45; do g++ -std=c++17 -O3 -Wall -Wextra -Werror "$s.cpp" -o "$s"; done
for m in {01..09}; do ./entry44 ../raw/month$m.bin ../raw/actkeys$m.bin ../raw/actx$m.bin; ./sequence ../raw/month$m.bin ../raw/actkeys$m.bin ../raw/seq45_$m.bin; ./tape45 ../raw/month$m.bin > tape_$m.csv; done
echo month,prefix_cases > prefix_qa.csv
for m in {01..09}; do n=$(./prefix45 ../raw/month$m.bin ../raw/actkeys$m.bin); echo "$m,$n" >> prefix_qa.csv; done
# Default uses the archived models. Set LN45_REFIT=1 to train all new folds from scratch.
if [[ ${LN45_REFIT:-0} == 1 ]]; then python research.py; else LN45_RESUME=1 python research.py; fi
python summarize.py
python audit45.py
python tape_qa.py

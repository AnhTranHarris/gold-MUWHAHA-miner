#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
W="${1:-/tmp/ln35}"; mkdir -p "$W"; export W
# Place original source archives and REAL tick log gzip parts in parent directory.
g++ -O3 -std=c++17 -Wall -Wextra -Werror extract.cpp -lz -o "$W/extract"
g++ -O3 -std=c++17 -Wall -Wextra -Werror scan.cpp -o "$W/scan"
g++ -O3 -std=c++17 -Wall -Wextra -Werror scan_profit.cpp -o "$W/scan_profit"
g++ -O3 -std=c++17 -Wall -Wextra -Werror portable.cpp -o "$W/portable"
g++ -O3 -std=c++17 -Wall -Wextra -Werror regrade.cpp -o "$W/regrade"
for f in ../GoldMuwahaha_R9_TickLog_REAL_TESTER_20260101_000000_part*.csv.gz; do "$W/extract" "$f" "$W/$(basename "$f" .csv.gz).bin"; done
python prepare.py "$W"
for m in 01 02 03 04 05 06 07 08 09; do "$W/scan" "$W/month$m.bin" "$W/rows$m.bin"; done
python research.py "$W" fit score eval
python adaptive.py "$W"
python - <<'PY'
import pandas as pd,numpy as np,zipfile,glob,os
w=os.environ['W'];z33=zipfile.ZipFile(glob.glob('../LN33_FIXED_ENTRY/*.zip')[0]);z34=zipfile.ZipFile(glob.glob('../LN34/*.zip')[0])
for m in range(5,10):
 a=pd.read_csv(z33.open(f'results/forward_1_{m:02}.csv.gz'),compression='gzip');b=pd.read_csv(z34.open(f'results/economic_only_{m:02}.csv.gz'),compression='gzip');a.to_csv(f'{w}/ln33_{m:02}.csv',index=False);b.to_csv(f'{w}/ln34_{m:02}.csv',index=False);np.unique(np.r_[a.decision_time_msc,b.decision_time_msc]).astype('i8').tofile(f'{w}/queries{m:02}.bin')
PY
for m in 05 06 07 08 09; do "$W/scan_profit" "$W/month$m.bin" "$W/queries_rows$m.bin" 9223372036854775807 "$W/queries$m.bin"; done
python integrate.py "$W"
python qa.py "$W"
python check_ledgers.py "$W"

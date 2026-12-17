#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Siblings: exact LN35, LN36, LN41, LN42, LN43 Clean; raw/month01..09.bin.
# If monthly binaries missing, restore through parent LN43 split_source.py and LN35 decoder;
# no other dataset or prior model refitting is required.
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3
python source_check.py
if [[ ! -f ../raw/y01.bin || ! -f ../raw/y09.bin || ! -f ../raw/k01.bin || ! -f ../raw/map09.npz ]]; then
 (cd ../LN43; g++ -O3 -std=c++17 -Wall -Wextra -Werror scan.cpp -o scan; python prepare.py)
fi
if [[ ! -f ../raw/env01.bin || ! -f ../raw/env09.bin ]]; then
 (cd ../LN43; g++ -O3 -std=c++17 -Wall -Wextra -Werror envelope.cpp -o envelope; printf '%02d\n' {1..9} | xargs -P 3 -I{} ./envelope ../raw/month{}.bin ../raw/k{}.bin ../raw/env{}.bin models)
fi
for s in sample replay intervention_sample intervention_live entry44; do g++ -O3 -std=c++17 -Wall -Wextra -Werror "$s.cpp" -o "$s"; done
g++ -O3 -std=c++17 -Wall -Wextra -Werror ../LN43/native_predict.cpp -o ../LN43/native_predict
python fit.py
python risk_grade.py
printf '%02d\n' {1..9} | xargs -P 3 -I{} ./replay ../raw/month{}.bin ../raw/k{}.bin ../raw/out44_{}.bin models
python grade.py
python fit_intervention.py
printf '%02d\n' {1..9} | xargs -P 3 -I{} ./intervention_live ../raw/month{}.bin ../raw/k{}.bin ../raw/live44_{}.bin models
python grade_intervention.py
python action.py
python verify.py

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
root="$(realpath "${1:?original restored triple_ledger_cumulative}")"
unset TL_CALIBRATED
c++ -O3 -std=c++20 -ffp-contract=off execution_driver.cpp -ldl -o execution_driver
# Exact projection matrix from authenticated original model bytes.
python - "$root" <<'PY'
import numpy as np,sys,pathlib
p=pathlib.Path(sys.argv[1])/'original_v16/heads_0_2.npz';z=np.load(p)
with open('../joined/projection.bin','wb') as f:
 for k in ('projection','phase'):f.write(np.ascontiguousarray(z[k],dtype='<f4').tobytes())
PY
for entry in "8000 317 sep8k" "8000 29 sep8k_repeat" "90000 4096 sep90k"; do
 read -r n chunk out <<< "$entry"
 ./execution_driver "$root/../tl_range05_scratch/raw/month09.bin" 5015135 "$n" "$root/engine_aovl_triple_native_catalog.so" tl_directional_native/original_models tl_directional_native/four.bin ../joined/projection.bin "$out" "$chunk"
done
for ext in pred orders actual_profit loss account; do cmp "sep8k.$ext" "sep8k_repeat.$ext"; done
c++ -O3 -std=c++20 ../joined/clock_reference.cpp -o clock_reference
./clock_reference "$root/../tl_range05_scratch/raw/month09.bin" 5015135 90000 sep90k.clock
python grade.py

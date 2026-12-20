#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export TL_INHERITED_RUNTIME="$(realpath "${1:?path to original restored triple_ledger_cumulative}")"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python - <<'PY'
import os,numpy as np
from pathlib import Path
z=np.load(Path(os.environ['TL_INHERITED_RUNTIME'])/'original_v16/heads_0_2.npz')
with open('projection.bin','wb') as f:
 for k in ('projection','phase'):f.write(np.ascontiguousarray(z[k],dtype='<f4').tobytes())
PY
c++ -O3 -std=c++17 -fPIC -shared -ffp-contract=off -I"$TL_INHERITED_RUNTIME" ../tl_native_source_routes/source_packet.cpp -o ../tl_native_source_routes/source_packet.so
c++ -O3 -std=c++20 -fPIC -shared -ffp-contract=off source_plane.cpp -o source_plane.so
c++ -O3 -std=c++20 clock_reference.cpp -o clock_reference
raw="$(dirname "$TL_INHERITED_RUNTIME")/tl_range05_scratch/raw"
./clock_reference "$raw/month02.bin" 3000000 12000 m02_3000000_12000.clock
./clock_reference "$raw/month09.bin" 5015135 8000 m09_5015135_8000.clock
python run_joined.py --month 2 --offset 3000000 --n 12000 --chunk 431
python run_joined.py --month 9 --offset 5015135 --n 8000 --chunk 317
python grade_joined.py

#!/usr/bin/env bash
# Connection-only staging; use unmodified, source-pinned original generators.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$(dirname "$here")
logs="$root/tl_run_results/chronological_pretraining"
data=${1:?usage: bash prepare_chronological_sources.sh /directory/with/ten/original/logger/parts}
mkdir -p "$logs"
for k in $(seq -w 1 10); do
  name="GoldMuwahaha_R9_TickLog_REAL_TESTER_20260101_000000_part${k}_of_10.csv.gz"
  test -f "$data/$name"
  if ! test -e "$root/$name"; then ln -s "$(realpath "$data/$name")" "$root/$name"; fi
done
cd "$here"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python -u - <<'PY' | tee "$logs/source_preparation.log"
from v12_full_month_inputs_archive_parity import prepare_original_sources
from restore_v12_reference import restore
from r5_historical_source import ensure
from pathlib import Path
import json
print(json.dumps(prepare_original_sources(range(1,10))),flush=True)
for m in range(1,10): restore((m,))
root=Path.cwd().parent
p=root/'tl_range05_scratch/raw/month01.bin'
s=ensure(1,p,p.stat().st_size//16,root/'tl_run_results/chronological_pretraining/r5_original_source_history')
print(json.dumps(s.meta),flush=True)
PY

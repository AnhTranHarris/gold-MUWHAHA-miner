#!/bin/bash
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
L="$D/../lifecycle_population"
W="$D/../runtime/triple_ledger_cumulative"
export LD_LIBRARY_PATH="$(realpath "$D/../native_profit_baseline/wu10/overrides"):$(realpath "$W")${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export LD_PRELOAD="$D/../mt5_baseline/native_spill.so"
mkdir -p "$L/spool"
export TL_NATIVE_SPOOL_DIR="$L/spool" TL_SPILL_DIR="$L/spool" OMP_WAIT_POLICY=PASSIVE GOMP_SPINCOUNT=0
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export TL_CONSOLIDATED_SPLIT="${TL_CONSOLIDATED_SPLIT:-1}"
exec python -u "$D/run.py" "$@"

#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
A="$D/../native_profit_baseline"
W="$D/../runtime/triple_ledger_cumulative"
S="$D/../mt5_baseline"
export LD_LIBRARY_PATH="$(realpath "$A/wu10/overrides"):$(realpath "$W")${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export LD_PRELOAD="$S/native_spill.so${LD_PRELOAD:+:$LD_PRELOAD}"
mkdir -p "$D/spool"
export TL_NATIVE_SPOOL_DIR="$D/spool" TL_NATIVE_SPOOL_THRESHOLD=33554432
export TL_SPILL_DIR="$D/spool" TL_SPILL_MAX_BYTES=2147483648 TL_SPILL_RESERVE_BYTES=2147483648
export TL_BASELINE_WU10=1 OMP_WAIT_POLICY=PASSIVE GOMP_SPINCOUNT=0
out="${1:?new output directory}"
shift
exec python -u "$D/run_coinexx_january.py" --out "$out" --chunk 1024 --source-complete --source-separate "$@"


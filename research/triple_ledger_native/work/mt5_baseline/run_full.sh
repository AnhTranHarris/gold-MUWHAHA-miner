#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
A="$D/../native_profit_baseline"
W="$D/../runtime/triple_ledger_cumulative"
: "${TL_BASELINE_SPOOL_DIR:=$D/spool}"
mkdir -p "$TL_BASELINE_SPOOL_DIR"
export LD_LIBRARY_PATH="$(realpath "$A/wu10/overrides"):$(realpath "$W")${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export LD_PRELOAD="$D/native_spill.so${LD_PRELOAD:+:$LD_PRELOAD}"
export TL_NATIVE_SPOOL_DIR="$(realpath "$TL_BASELINE_SPOOL_DIR")"
export TL_NATIVE_SPOOL_THRESHOLD=33554432
export TL_SPILL_DIR="$TL_NATIVE_SPOOL_DIR"
export TL_SPILL_MAX_BYTES="${TL_SPILL_MAX_BYTES:-2147483648}"
export TL_SPILL_RESERVE_BYTES="${TL_SPILL_RESERVE_BYTES:-2147483648}"
export TL_BASELINE_WU10=1
export OMP_WAIT_POLICY=PASSIVE GOMP_SPINCOUNT=0
OUT="${1:?Supply a new output folder, e.g. /path/to/JanSep_baseline}"
exec python -u "$D/run.py" --out "$OUT" --months 9

#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")/.." && pwd)"
: "${TL_SPOOL_DIR:?Set TL_SPOOL_DIR to a spacious real local filesystem (not tmpfs)}"
: "${TL_SPILL_GIB:?Set TL_SPILL_GIB to a positive scratch capacity your disk can support}"
RESERVE="${TL_DISK_RESERVE_GIB:-8}"
RAM="${TL_RAM_RESERVE_GIB:-2}"
PY="${TL_PYTHON:-python3.12}"
if [[ -n "${TL_VENV:-}" ]]; then
  [[ -x "$TL_VENV/bin/python" ]] || "$PY" -m venv "$TL_VENV"
  PY="$TL_VENV/bin/python"
fi
"$PY" -m pip install numpy==2.3.5 pandas==2.2.3 scipy==1.17.0 scikit-learn==1.8.0 numba==0.68.1 llvmlite==0.50.0 lightgbm==4.7.0
"$PY" -m pip install torch==2.16.0+cpu --index-url https://download.pytorch.org/whl/cpu
if [[ -n "${TL_RAW_DIR:-}" ]]; then
 "$PY" "$D/wu07/preflight.py" --spool-dir "$TL_SPOOL_DIR" --spill-max-gib "$TL_SPILL_GIB" --reserve-gib "$RESERVE" --raw-dir "$TL_RAW_DIR"
else
 "$PY" "$D/wu07/preflight.py" --spool-dir "$TL_SPOOL_DIR" --spill-max-gib "$TL_SPILL_GIB" --reserve-gib "$RESERVE"
fi
exec "$PY" -u "$D/run_campaign_wu07.py" --parallel 1 --spool-dir "$TL_SPOOL_DIR" --min-free-gib "$RAM" --min-disk-gib "$RESERVE" --spill-max-gib "$TL_SPILL_GIB" --control-dir "$D/wu07/resident" "$@"

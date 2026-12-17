#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")/.." && pwd)"
# The environment may be rebuilt while its workspace persists. Restore the
# exact tested dependencies only when not already installed at these versions.
if ! python -c 'import numba, llvmlite, lightgbm; assert (numba.__version__,llvmlite.__version__,lightgbm.__version__)==("0.68.1","0.50.0","4.7.0")'; then
 python -m pip install --no-cache-dir numba==0.68.1 llvmlite==0.50.0 lightgbm==4.7.0
fi
if ! python -c 'import torch; assert torch.__version__=="2.16.0+cpu"'; then
 python -m pip install --no-cache-dir 'torch==2.16.0+cpu' --index-url https://download.pytorch.org/whl/cpu
fi
# Use a sufficiently large local disk. A file-backed native allocation is
# scratch, not a portable heap checkpoint. Do not use /tmp tmpfs.
SPOOL="${TL_SPOOL_DIR:-$D/wu05/spool}"
mkdir -p "$SPOOL" "$D/wu05/resident"
exec python -u "$D/run_campaign_wu04.py" --parallel 1 --spool-dir "$SPOOL" --min-free-gib 1.5 --min-disk-gib 2.0 --control-dir "$D/wu05/resident" "$@"

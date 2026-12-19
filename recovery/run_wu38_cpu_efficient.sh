#!/bin/bash
# Exact WU37 numerical-library thread budget; no trading flags changed.
set -euo pipefail
cd "$(dirname "$0")/.."
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
exec bash recovery/run_wu37_upstream.sh "$@"

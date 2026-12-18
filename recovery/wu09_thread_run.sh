#!/bin/bash
# Pin original requested single-thread settings before Python's early Numba import.
# Keep NUMBA environment unchanged until original runner so the compiled cache
# fingerprint and its established qualification are unmodified.
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
exec bash "$(dirname "$0")/wu05_run.sh" "$@"

#!/usr/bin/env bash
# Run only after restoring the previous cumulative archive + this delta.
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export TL_QUOTE_ROOT="${TL_QUOTE_ROOT:-$(dirname "$PWD")/tl_range05_scratch/raw}"
# The focused previous native driver uses its original relative quote location.
# Original month02–04 raw files must match cold_start/RAW_QUOTES.sha256.
# Recompile only if the provided native binaries cannot run on the host.
python -m py_compile plerci_reserve_connection.py run_plerci_reserve_cumulative.py
python verify_plerci28_39_native.py 4
python verify_plerci28_39_prior_day.py

#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_WU38_ZSTD=1
# Exactly the thread budget used for the measured candidate.
exec bash recovery/run_wu38_cpu_efficient.sh "$@"

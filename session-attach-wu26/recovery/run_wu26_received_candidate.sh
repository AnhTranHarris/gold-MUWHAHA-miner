#!/bin/bash
# Received-stream recovery candidate. Does not enable live broker trading.
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_DETACHED_RECEIVED=1 TL_DETACHED_DENY_ARCHIVE=1 TL_RECOVERY_BOUNDARY=1
exec bash recovery/run_approved_wu16.sh "$@"

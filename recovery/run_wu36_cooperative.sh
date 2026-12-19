#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_COOPERATIVE_RECOVERY=1
exec bash recovery/run_wu35_native_journal.sh "$@"

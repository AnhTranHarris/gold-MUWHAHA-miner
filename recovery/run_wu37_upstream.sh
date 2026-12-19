#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_UPSTREAM_RECOVERY=1
exec bash recovery/run_wu36_cooperative.sh "$@"

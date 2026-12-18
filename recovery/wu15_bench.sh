#!/bin/bash
set -euo pipefail
export TL_TRAJECTORY="${2:-1}" TL_TRAJECTORY_VERIFY="${3:-0}" TL_TRAJECTORY_SELECTIVE="${5:-0}"
name="$1"; base="${4:-wu15_control}"
bash recovery/wu14_bench.sh "$name" 1 0 1 "$base"

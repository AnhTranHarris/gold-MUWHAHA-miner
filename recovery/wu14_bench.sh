#!/bin/bash
set -euo pipefail
# Reuse the complete approved WU13 configuration.
export TL_WITNESS="${2:-1}" TL_WITNESS_VERIFY="${3:-0}" TL_WITNESS_BLOCKS="${4:-1}"
name="$1"; base="${5:-wu14_control}"
bash recovery/wu13_bench.sh "$name" 1 0 "$base"

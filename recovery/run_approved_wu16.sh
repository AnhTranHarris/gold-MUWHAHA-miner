#!/bin/bash
# WU16A+B qualified exact resident-source, feature and native projection reuse over WU14.
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_RESIDENT_HOLD=1 TL_RESIDENT_HOLD_VERIFY=0 TL_RESIDENT_HOLD_NATIVE=1
export TL_TRAJECTORY=0 TL_TRAJECTORY_VERIFY=0 TL_TRAJECTORY_SELECTIVE=0
exec bash recovery/run_approved_wu14.sh "$@"

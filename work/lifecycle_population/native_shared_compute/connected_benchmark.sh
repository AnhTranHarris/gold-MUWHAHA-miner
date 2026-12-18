#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export LD_LIBRARY_PATH="$(realpath ../../runtime/triple_ledger_cumulative):${LD_LIBRARY_PATH:-}"
for mode in reference candidate; do
  echo "RUN $mode"
  python -u run_connected.py "$mode" 8 30000 >"connected_${mode}.log" 2>&1
  tail -1 "connected_${mode}.log"
done

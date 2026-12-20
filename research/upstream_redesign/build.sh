#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
: "${TL_INHERITED_RUNTIME:?set inherited runtime root}"
g++ -O3 -std=c++17 -shared -fPIC -I"$TL_INHERITED_RUNTIME" "$D/v12_stream_exact.cpp" -o "$D/v12_stream_core.so"
g++ -O3 -std=c++17 -ffp-contract=off -shared -fPIC "$D/v13_batch.cpp" -o "$D/v13_batch.so"
python "$D/../single_execution_owner/build_owner.py"

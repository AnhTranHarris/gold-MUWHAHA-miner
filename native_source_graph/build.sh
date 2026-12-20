#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export TL_INHERITED_RUNTIME="$(realpath "${1:?restored original runtime path}")"
export PYTHONPATH="$TL_INHERITED_RUNTIME${PYTHONPATH:+:$PYTHONPATH}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python pack_graph.py "$TL_INHERITED_RUNTIME" source_graph.next.bin
# Reproduce the protected archive bytes before executing a candidate.
python - <<'PY'
import json
from pathlib import Path
a=json.loads(Path('source_graph.pins.json').read_text())
b=json.loads(Path('source_graph.next.pins.json').read_text())
assert a==b,'Source bank differs from protected source pins'
PY
g++ -O3 -ffp-contract=off -std=c++17 -shared -fPIC graph.cpp "$TL_INHERITED_RUNTIME/v18_memory.cpp" -o source_graph.next.so
mv source_graph.next.bin source_graph.bin
mv source_graph.next.so source_graph.so
rm source_graph.next.pins.json

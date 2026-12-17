#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
(cd "$here" && sha256sum -c SHA256SUMS)
run=$(mktemp -d /tmp/aovl5-repro.XXXXXX)
cp "$here"/* "$run"/
mkdir -p /tmp/aovl5
cd "$run"
g++ -O3 -std=c++17 sequence.cpp -o /tmp/aovl5/seq
g++ -O3 -std=c++17 transition.cpp -o /tmp/aovl5/trans
for m in $(seq -f '%02g' 1 9); do
  test -s /tmp/aovl5/seq$m.bin || /tmp/aovl5/seq /tmp/aovl2/raw/month$m.bin /tmp/aovl2/work/rows$m.bin /tmp/aovl5/seq$m.bin
done
python research.py
python - <<'PY'
import numpy as np
for m in range(1,10):np.load(f'/tmp/aovl5/pred{m}.npz')['f'].astype('<i4').tofile(f'/tmp/aovl5/f{m:02}.bin')
PY
for m in $(seq -f '%02g' 1 9); do
 for k in 0 1 2; do
  test -s /tmp/aovl5/trans$m-$k.bin || /tmp/aovl5/trans /tmp/aovl2/raw/month$m.bin /tmp/aovl5/f$m.bin /tmp/aovl5/trans$m-$k.bin "$k"
 done
done
rm -f transition_monthly.csv # scratch copy only, force fresh grading
python transition_research.py
python local_authority.py
python qa.py
printf 'Reproduced outputs: %s\n' "$run"

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
DATA="${1:-/mnt/data}"; SCRATCH="${2:?supply scratch directory}"
mkdir -p "$SCRATCH/raw"
g++ -O3 -std=c++17 original_r99/restore.cpp -lz -o "$SCRATCH/restore_quotes"
g++ -O3 -std=c++17 original_r99/r99_scan.cpp -o "$SCRATCH/scan99"
for p in "$DATA"/GoldMuwahaha_R9_TickLog_REAL_TESTER_*part*_of_10.csv.gz; do i=$(basename "$p" | sed -E 's/.*part([0-9]+)_of.*/\1/'); "$SCRATCH/restore_quotes" "$p" "$SCRATCH/raw/p$i"; done
for m in {1..9}; do cat "$SCRATCH"/raw/p*_${m}.bin > "$SCRATCH/raw/month0$m.bin"; done
python - "$SCRATCH" <<'PY'
import pathlib,sys,hashlib
D=pathlib.Path(sys.argv[1])/'raw'
for line in pathlib.Path('original_v16/RAW_QUOTES.sha256').read_text().splitlines():
 h,f=line.split();p=D/pathlib.Path(f).name;assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()==h
PY

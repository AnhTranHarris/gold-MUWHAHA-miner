#!/usr/bin/env bash
set -euo pipefail
# Extract this archive to a NEW research working directory. The parent directory
# must contain the 10 REAL tester gzip parts and the 2 original ledger archives.
cd "$(dirname "$0")"
test ! -e trained && test ! -e month01.bin || { echo 'Refusing to overwrite existing results; use a fresh source-only copy.' >&2; exit 1; }
g++ -O3 -std=c++17 extract.cpp -lz -o extract
g++ -O3 -std=c++17 rebuild.cpp -lz -o rebuild
for p in ../GoldMuwahaha_R9_TickLog_REAL_TESTER_20260101_000000_part*_of_10.csv.gz; do b=$(basename "$p" .csv.gz); ./extract "$p" "$b.bin"; done
python verify_quotes.py
python provenance.py
python train_all.py
python real_qa.py
python regrade.py

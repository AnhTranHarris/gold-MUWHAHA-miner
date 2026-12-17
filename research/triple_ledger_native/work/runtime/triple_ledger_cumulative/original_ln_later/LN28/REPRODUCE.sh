#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Requires pinned parent roots LN27, LN26, LN_COOP, LN_FULL_RECONSTRUCTION and original ledger ZIPs as siblings.
# Restore parent executable checkpoints and rebuild only required parent caches if they are absent.
mkdir -p work results
for f in score compete independent_grade; do
  dest="$f"; [[ "$f" == independent_grade ]] && dest=grade
  g++ -std=c++17 -O3 -Wall -Wextra -Werror "$f.cpp" -o "work/$dest"
done
python -u research.py fit
python -u research.py score
python -u decode.py
python -u role.py fit
python -u role.py score
python -u role_policy.py
python -u qa.py

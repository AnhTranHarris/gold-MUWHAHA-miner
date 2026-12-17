#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Run only in a distinct research output directory; original preserved checkpoints are immutable.
g++ -std=c++17 -O3 -march=native -I../LN_FULL_RECONSTRUCTION query_score.cpp -lz -o query_score
python query_features.py
python research.py
python rank_router.py
python full_authority.py
python portable_qa.py
python portable_full_qa.py
python independent.py

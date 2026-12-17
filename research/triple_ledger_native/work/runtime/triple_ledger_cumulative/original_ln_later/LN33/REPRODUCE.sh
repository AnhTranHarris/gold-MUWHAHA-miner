#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p work results
g++ -O3 -std=c++17 -Wall -Wextra -Werror replay.cpp -o work/replay
g++ -O3 -std=c++17 -Wall -Wextra -Werror test_engine.cpp -o work/test_engine
work/test_engine
export OPENBLAS_NUM_THREADS=1
python run.py 5 6 7 8 9
python qa.py
python integrate.py
python full_verify.py

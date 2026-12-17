#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p /tmp/ln40
g++ -O3 -std=c++17 -Wall -Wextra -Werror grade.cpp -o /tmp/ln40/grade
g++ -O3 -std=c++17 -Wall -Wextra -Werror vote.cpp -o /tmp/ln40/vote
OPENBLAS_NUM_THREADS=1 python benchmark.py
./run_native.sh

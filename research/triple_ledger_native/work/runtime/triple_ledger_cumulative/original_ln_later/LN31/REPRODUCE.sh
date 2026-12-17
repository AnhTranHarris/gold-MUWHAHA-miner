#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p work results
g++ -std=c++17 -O3 -march=native -Wall -Wextra -Werror quote_geometry.cpp -o work/quote_geometry
g++ -std=c++17 -O3 -march=native -Wall -Wextra -Werror episode.cpp -o work/episode
seq 1 9 | xargs -P 2 -I{} python study.py prep {}
python study.py fit
python study.py eval
python cycle_audit.py
python renewal.py
seq 1 9 | xargs -P 2 -I{} python episode_study.py prep {}
python episode_study.py fit
python episode_study.py eval
python state_gap.py
python uncertain_state.py
python retain_direct.py
python exit_state_audit.py
python post_exit.py
python qa.py inputs
python qa.py grade

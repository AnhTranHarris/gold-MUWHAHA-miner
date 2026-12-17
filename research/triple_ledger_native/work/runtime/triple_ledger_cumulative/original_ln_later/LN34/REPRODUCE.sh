#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Existing pinned upstream folders and regenerable caches must be present. No reference labels enter live state.
mkdir -p work results
for name in lifecycle event_clock benchmark; do g++ -O3 -std=c++17 -Wall -Wextra -Werror "$name.cpp" -o "work/$name"; done
for m in 05 06 07 08 09; do
 work/lifecycle ../LN_FULL_RECONSTRUCTION/month$m.bin ../LN33_FIXED_ENTRY/work/a$m.bin ../LN33_FIXED_ENTRY/work/t$m.bin work/life$m.bin work/out$m.bin
 work/event_clock ../LN_FULL_RECONSTRUCTION/month$m.bin ../LN33_FIXED_ENTRY/work/a$m.bin work/event$m.bin
done
python develop.py fit score eval
python paired.py
python competing.py fit
python competing.py score
python competing.py eval
python save_compete.py
python event_condition.py
python event_research.py
python benchmark.py
python qa.py
python portable.py

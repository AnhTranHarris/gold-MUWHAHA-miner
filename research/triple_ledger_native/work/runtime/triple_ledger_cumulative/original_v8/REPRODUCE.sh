#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Reuse verified v7 inputs and parent shadow scores, v6 replay header, and original monthly binaries.
# Scratch-only generation; no writes to protected parent files.
mkdir -p /tmp/aovl8/{r0,r1}
for p in scan router experts qa_scan; do g++ -std=c++17 -O3 -Wall -Wextra "$p.cpp" -o "/tmp/aovl8/$p"; done
for m in {1..9}; do
 /tmp/aovl8/scan /tmp/aovl7/input$m.bin /tmp/aovl2/raw/month0$m.bin /tmp/aovl8/m$m
 /tmp/aovl8/qa_scan /tmp/aovl7/input$m.bin /tmp/aovl2/raw/month0$m.bin
 done
for mode in 0 1; do
 python fit.py "$mode"
 /tmp/aovl8/router /tmp/aovl8/ /tmp/aovl8/r$mode/ "$mode"
 /tmp/aovl8/experts /tmp/aovl8/ /tmp/aovl8/r$mode/ "$mode"
 python robust.py "$mode"
 python opportunity.py "$mode"
 done
python grade.py
python opportunity_grade.py
python qa.py
python qa_opportunity.py
python preserve.py

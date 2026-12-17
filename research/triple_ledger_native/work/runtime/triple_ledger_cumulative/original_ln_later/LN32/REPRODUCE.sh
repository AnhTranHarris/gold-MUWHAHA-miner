#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p results work
# Requires sibling LN31_AUDIT/work/meta05..09.npz, original ledger archives, LN_FULL_RECONSTRUCTION quote/target files and LN30_REMEDIATION/research.py. Verify against results/source_pins.json.
g++ -O3 -march=native -std=c++17 -Wall -Wextra -Werror corrective.cpp -o work/corrective
g++ -O3 -march=native -std=c++17 -Wall -Wextra -Werror online.cpp -o work/online
python prep.py 5 6 7 8 9
python fit.py fit economic
python fit.py fit weighted
rm work/features??.bin
for m in 05 06 07 08 09; do work/corrective ../LN_FULL_RECONSTRUCTION/month$m.bin work/c$m.bin work/raw$m.bin; done
python posterior.py
python fit.py fit posterior
rm work/postfeat??.npy work/postfit??.npy
for m in 05 06 07 08 09; do work/corrective ../LN_FULL_RECONSTRUCTION/month$m.bin work/c$m.bin work/rawfast$m.bin fast; done
LN32_TAG=fast python posterior.py
python fit.py fit posteriorfast
rm work/postfeatfast??.npy work/postfitfast??.npy
python fit.py eval economic weighted posterior posteriorfast
python diag.py
python lifecycle.py
python qa.py
python portable.py

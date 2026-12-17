#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
seq -f '%02g' 1 9 | xargs -P 4 -I{} bash -c 'i="$1"; work/score work/features$i.bin results/direct.txt results/arrival.txt results/direction.txt results/role.txt > work/scores$i.bin.tmp 2>work/score$i.log && mv work/scores$i.bin.tmp work/scores$i.bin' _ {}

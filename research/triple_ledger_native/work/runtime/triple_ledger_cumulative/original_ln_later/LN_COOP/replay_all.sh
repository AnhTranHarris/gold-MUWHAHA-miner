#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
Q="$(cd ../LN_FULL_RECONSTRUCTION && pwd)"
for v in 16 19 21 25; do (
 cd "$v"
 case "$v" in
 16) args=(rolling_control.txt fib_grid.txt lattice.txt lattice_only.txt);;
 19) args=(additive.txt graph.txt);;
 21) args=(control_aux.txt micro_control.txt micro_supervised.txt);;
 25) args=(proto.txt);;
 esac
 for m in 05 06 07 08 09; do
   if [ -s "raw$m.bin" ]; then continue; fi
   ./replay "$Q/month$m.bin" score "${args[@]}" > "raw$m.tmp" 2> "raw$m.log"
   mv "raw$m.tmp" "raw$m.bin"
   echo "$v $m completed $(date +%T)" >> ../progress.log
 done
) & done
wait

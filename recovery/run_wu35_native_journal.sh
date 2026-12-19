#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TL_NATIVE_JOURNAL=1
out=''
argv=("$@")
for ((i=0;i<${#argv[@]};i++)); do if [[ ${argv[i]} == --out ]]; then out=${argv[i+1]}; fi; done
[[ -n $out && -d "$TL_WU35_PARENT" ]]
mkdir -p "$out"
export TL_WU35_JOURNAL_DIR="$out/h06_journals"
mkdir "$TL_WU35_JOURNAL_DIR"
exec bash recovery/run_wu34_native_candidate.sh "$@"

#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
seq -f '%02g' 1 9 | xargs -P 4 -I{} bash -c 'i="$1"; q=(); [[ ! -f work/query$i.txt ]] || q=(work/query$i.txt); work/clock ../LN_FULL_RECONSTRUCTION/month$i.bin "${q[@]}" > work/features$i.bin.tmp 2>work/scan$i.log && mv work/features$i.bin.tmp work/features$i.bin' _ {}

#!/bin/bash
set -euo pipefail
O=$(cd "$(dirname "$0")" && pwd);cd "$O"
# Requires original raw quote, candidate, regime and morphology caches and the sealed v20 working source.
# Restore earlier caches from their pinned predecessor reproduction packages if missing.
sha256sum -c PARENT.sha256
for p in RAW_QUOTES RECOVERED REGIME OFFER_CACHE MORPHOLOGY; do sha256sum -c "$p.sha256"; done
mkdir -p /tmp/aovl21 /tmp/aovl20
g++ -O3 -std=c++17 -shared -fPIC /mnt/data/AOVL30_v20/router.cpp -o /tmp/aovl20/router.so
g++ -O3 -std=c++17 duration.cpp -o /tmp/aovl21/duration
g++ -O3 -std=c++17 renewal.cpp -o /tmp/aovl21/renewal
g++ -O3 -std=c++17 /mnt/data/AOVL30_v20/audit.cpp -o /tmp/aovl21/audit
# Existing done markers preserve completed outputs. Refit only in a fresh copy with no done markers.
if [ "${1:-verify}" = rebuild ]; then
 for m in {1..9}; do bash run_month.sh "$m"; done
 for m in {1..9}; do bash run_renewal.sh "$m"; done
fi
for m in {1..9}; do python verify.py "$m"; done
python prefix_qa.py # requires the companion bounded sample archive for unconditional comparison
python summarize.py

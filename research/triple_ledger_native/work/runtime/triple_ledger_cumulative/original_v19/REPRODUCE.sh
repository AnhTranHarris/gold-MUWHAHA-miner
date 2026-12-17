#!/bin/bash
set -euo pipefail
O=$(cd "$(dirname "$0")" && pwd); T=/tmp/aovl19
mkdir -p "$T" "$T/paired"
for pin in PARENT RAW_QUOTES RECOVERED REGIME OFFER_CACHE; do sha256sum -c "$O/$pin.sha256"; done
g++ -O3 -std=c++17 "$O/stages.cpp" -o "$T/stages"
g++ -O3 -std=c++17 -shared -fPIC "$O/router.cpp" -o "$T/router.so"
g++ -O3 -std=c++17 "$O/audit.cpp" -o "$T/audit"
g++ -O3 -std=c++17 "$O/logger_audit.cpp" -lz -o "$T/logger_audit"
# Main research and verification; each month is separately checkpointed.
for m in {1..9}; do bash "$O/run_month.sh" "$m"; python "$O/verify.py" "$m"; done
for m in {1..9}; do
 if [[ ! -f "$O/paired_done$m" ]]; then python "$O/transition.py" "$m"; fi
 python "$O/verify.py" "$m" paired
 if ((m>2)); then old=$((m-2)); rm -f "$T/paired/m$old.0" "$T/paired/m$old.1" "$T/paired/m$old.2" "$T/paired/m$old.rows" "$T/paired/done_scan$old" "$T/paired/pred$old.npz"; fi
done
python "$O/forensics.py"
python "$O/pack_decisions.py" pack
python "$O/prefix_qa.py" 8
python "$O/prefix_qa.py" 9
python "$O/summarize.py"

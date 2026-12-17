#!/bin/bash
set -euo pipefail
O=$(cd "$(dirname "$0")" && pwd); T=/tmp/aovl20
mkdir -p "$T"
for pin in PARENT RAW_QUOTES RECOVERED REGIME OFFER_CACHE; do sha256sum -c "$O/$pin.sha256"; done
g++ -O3 -std=c++17 "$O/hazard.cpp" -o "$T/hazard"
g++ -O3 -std=c++17 "$O/passage.cpp" -o "$T/passage"
g++ -O3 -std=c++17 "$O/audit.cpp" -o "$T/audit"
g++ -O3 -std=c++17 -shared -fPIC "$O/router.cpp" -o "$T/router.so"
# Run in a fresh working extraction; each month is independent checkpointed output,
# but subsequent fitting uses the preceding two months' deterministic samples and prior scores.
# To audit the sealed decisions only, unpack then run verify.py for each month and pass.
for m in {1..9}; do bash "$O/run_month.sh" "$m"; python "$O/verify.py" "$m"; done
for m in {1..9}; do bash "$O/run_passage.sh" "$m"; python "$O/verify.py" "$m" pass; done
python "$O/summarize.py"
python "$O/forensics.py"
python "$O/ledger.py"
python "$O/prefix_qa.py"
python "$O/pack_decisions.py" pack

#!/usr/bin/env bash
# Rebuild only in a fresh private generated stage. The inherited root is read-only.
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
R="$(realpath "${1:?protected runtime}")"
S="$(realpath -m "${2:?fresh candidate stage}")"
[[ ! -e "$S" && ! -e "$S.historical" ]]
python "$D/../shared_evidence_plane/build_candidate.py" "$R" "$S" --lineage "$D/.."
python "$D/../historical_independence/install.py" "$S" "$S.historical"
python "$D/install_native_retention.py" "$S" "$S.historical"
python "$D/../historical_independence/bootstrap.py" "$S"
python "$D/../operational_retirement/install_source.py" "$S"
sed 's/engine_aovl_evidence_owner.so/engine_aovl_native_retention.so/g' "$S/.build_shared_evidence.sh" > "$S/.build_native_retention.sh"
bash "$S/.build_native_retention.sh"
g++ -std=c++17 -O3 -fPIC -shared -I "$R" "$D/v13_compact.cpp" -o "$S/v13_compact.so"
g++ -std=c++17 -O3 -fPIC -shared -ffp-contract=off "$D/feature_pack.cpp" -o "$S/feature_pack.so"

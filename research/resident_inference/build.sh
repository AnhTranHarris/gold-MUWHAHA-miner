#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
R="$(realpath "${1:?protected runtime}")"
scratch=$(mktemp -d)
cleanup(){ for f in "$scratch"/*.hpp; do [[ -e "$f" ]] && mv "$f" "$R/"; done;rm -f "$R/source_quote_view.hpp" "$R/.build_resident.sh";rm -rf "$scratch"; }
trap cleanup EXIT
python "$D/generate.py" "$R" "$D/overlay"
for f in "$D"/overlay/*.hpp; do cp "$R/${f##*/}" "$scratch/";cp "$f" "$R/";done
cp "$D/../shared_source_plane/source_quote_view.hpp" "$R/"
sed 's/clang++ -O0 -std=c++17/g++ -O2 -ffp-contract=off -std=c++17/g;s/engine_aovl_triple_native_catalog.so/engine_aovl_resident.so/g' "$R/build_triple_native_catalog.sh" > "$R/.build_resident.sh"
bash "$R/.build_resident.sh"
g++ -O3 -std=c++20 -ffp-contract=off -shared -fPIC "$D/bank.cpp" -ldl -o "$D/bank.so"
g++ -O3 -std=c++20 -ffp-contract=off -shared -fPIC "$D/dense.cpp" -o "$D/dense.so"

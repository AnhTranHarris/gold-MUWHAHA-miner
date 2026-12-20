#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
R="$(realpath "${1:?protected runtime}")"
scratch=$(mktemp -d)
# Quoted includes resolve relative to the original headers. Install the
# replacement data plane for a single build, then restore protected sources.
cleanup(){ for f in "$scratch"/*.hpp; do [[ -e "$f" ]] && mv "$f" "$R/"; done; rm -f "$R/source_quote_view.hpp" "$R/.build_source_plane.sh"; rm -rf "$scratch"; }
trap cleanup EXIT
python "$D/generate.py" "$R" "$D/overlay"
for f in "$D"/overlay/*.hpp; do cp "$R/${f##*/}" "$scratch/"; cp "$f" "$R/"; done
cp "$D/source_quote_view.hpp" "$R/"
sed 's/clang++ -O0 -std=c++17/g++ -O2 -ffp-contract=off -std=c++17/g;s/engine_aovl_triple_native_catalog.so/engine_aovl_shared_source_plane.so/g' "$R/build_triple_native_catalog.sh" > "$R/.build_source_plane.sh"
bash "$R/.build_source_plane.sh"
g++ -std=c++17 -O3 -ffp-contract=off -shared -fPIC "$D/routes.cpp" -o "$D/routes.so"

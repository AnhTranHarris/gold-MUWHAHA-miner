#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
R="$(realpath "${1:?protected runtime}")"
scratch=$(mktemp -d)
cleanup(){ for f in "$scratch"/*.hpp; do [[ -e "$f" ]] && mv "$f" "$R/"; done;rm -f "$R/source_quote_view.hpp" "$R/source_policy.hpp" "$R/.build_event_policy.sh";rm -rf "$scratch"; }
trap cleanup EXIT
python "$D/generate.py" "$R" "$D/overlay"
for f in "$D"/overlay/*.hpp; do cp "$R/${f##*/}" "$scratch/";cp "$f" "$R/";done
cp "$D/../shared_source_plane/source_quote_view.hpp" "$R/";cp "$D/source_policy.hpp" "$R/"
sed 's/clang++ -O0 -std=c++17/g++ -O2 -ffp-contract=off -std=c++17/g;s/engine_aovl_triple_native_catalog.so/engine_aovl_event_policy.so/g' "$R/build_triple_native_catalog.sh" > "$R/.build_event_policy.sh"
if [[ "${TL_EVENT_VIEWS:-1}" == 1 ]]; then
 python "$D/build_views.py" "$R" "$D/views"
 python - "$R/.build_event_policy.sh" <<'PY2'
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
names=('v6_geometry','v7_geometry','v8_scan','v9_scan','v10_scan','v11_scan')
line="\n".join(f"s=s.replace('-l:{n}.so','-l:{n}_view.so')" for n in names)
s=s.replace("subprocess.run(['bash'",""+line+"\nsubprocess.run(['bash'")
p.write_text(s)
PY2
fi
bash "$R/.build_event_policy.sh"
g++ -O3 -std=c++17 -ffp-contract=off -shared -fPIC "$D/geometry.cpp" -o "$D/geometry.so"
g++ -O3 -std=c++17 -ffp-contract=off -shared -fPIC "$D/union.cpp" -o "$D/union.so"

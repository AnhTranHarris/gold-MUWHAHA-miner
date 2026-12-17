#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
bash build_v12.sh
g++ -O2 -std=c++17 v13_scan_original.cpp -o v13_scan_original
g++ -O2 -std=c++17 v13_neighbor_original.cpp -o v13_neighbor_original
g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic original_v13/router.cpp -o v13_router.so
g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic v13_stream_router.cpp -o v13_stream_router.so
g++ -O2 -std=c++17 -shared -fPIC v13_fixture_native.cpp -o v13_fixture_native.so

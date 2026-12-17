#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
for f in original_competition original_paired stream_release; do g++ -std=c++17 -O3 -shared -fPIC native/$f.cpp -o native/$f.so; done
g++ -std=c++17 -O3 -shared -fPIC r03/stream_release.cpp -o r03/stream_release.so
g++ -std=c++17 -O3 -shared -fPIC transport/native.cpp -o transport/native.so
g++ -std=c++17 -O3 -shared -fPIC independent_account.cpp -o verify.so

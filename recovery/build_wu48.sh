#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
W=work/lifecycle_population/warm_lifecycle
g++ -O3 -fno-fast-math -ffp-contract=off -shared -fPIC "$W/wu48_source_packet.cpp" -o "$W/_wu48_source_packet.so"
g++ -O3 -shared -fPIC "$W/wu48_sampler.cpp" -o "$W/_wu48_sampler.so"

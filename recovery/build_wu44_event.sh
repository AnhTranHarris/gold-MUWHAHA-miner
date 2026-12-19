#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
W=work/lifecycle_population/warm_lifecycle
g++ -O3 -fPIC -shared -std=c++17 -fno-fast-math -ffp-contract=off "$W/wu44_observer_event.cpp" "$W/observer_forecasts.cpp" "$W/observer_packet.cpp" "$W/hazard_coop.cpp" "$W/surface_coop.cpp" -o "$W/_wu44_observer_event.so"

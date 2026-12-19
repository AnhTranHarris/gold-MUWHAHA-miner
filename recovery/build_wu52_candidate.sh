#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
W="$PWD/work/lifecycle_population/warm_lifecycle"
test -s "$W/generated_wu40.cpp" && test -d "$W/native_overlay_wu40"
# Never mutate original source or protected engine. Derive a fresh isolated overlay.
if [ -e "$W/native_overlay_wu52" ]; then
  test -d "$W/native_overlay_wu52" && test ! -L "$W/native_overlay_wu52"
  rm -rf -- "$W/native_overlay_wu52"
fi
mkdir "$W/native_overlay_wu52"
cp -as "$W/native_overlay_wu40/." "$W/native_overlay_wu52/"
python "$W/patch_wu52_graph.py" "$W/native_overlay_wu52"
bash "$W/build_wu52_graph.sh"

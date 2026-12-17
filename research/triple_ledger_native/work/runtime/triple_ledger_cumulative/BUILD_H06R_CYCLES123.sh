#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
src=(original_h06r_dependencies/*CYCLE1*/H06R/engine.cpp)
# Retain the original source byte-for-byte. The independent loss teacher mirrors
# its economic mark, not the physical quote stream or the Actual book.
python - "${src[0]}" <<'PY'
import pathlib,sys
p=pathlib.Path(sys.argv[1]);s=p.read_text()
a='return s[i]?q[u].b-q[j].a-2:q[j].b-q[u].a-2;'
b='return -(s[i]?q[u].b-q[j].a-2:q[j].b-q[u].a-2);'
assert s.count(a)==1
pathlib.Path('h06r_cycle1_loss_teacher.cpp').write_text(s.replace(a,b))
PY
g++ -O3 -std=c++17 -shared -fPIC "${src[0]}" -o h06r_cycle1_original.so
g++ -O3 -std=c++17 -shared -fPIC h06r_cycle1_loss_teacher.cpp -o h06r_cycle1_loss_teacher.so
g++ -O3 -std=c++17 -shared -fPIC original_h06r_cycle3/context.cpp -o h06r_cycle3_original.so

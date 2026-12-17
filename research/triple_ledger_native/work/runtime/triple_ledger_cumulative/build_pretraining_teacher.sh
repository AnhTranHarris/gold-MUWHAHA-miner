#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
P="$PWD/parent"; A="$PWD/addenda/advanced_sources/advisers"
scratch=$(mktemp -d); trap 'rm -rf "$scratch"' EXIT
python - "$scratch/engine.cpp" <<'PY'
import pathlib,sys
s=pathlib.Path('engine_aovl.cpp').read_text()
line=next(x for x in s.splitlines() if x.startswith('extern "C" int hg_range05_full_bind_with_reference('))
mark='// Separate original R64 source domain, no Actual/Profit/Loss settlement identity forged.'
assert s.count(mark)==1
# Strictly separate teacher binding. The ordinary source and all general research overrides remain unchanged.
line=line.replace('hg_range05_full_bind_with_reference','hg_range05_pretraining_reference_bind')
pathlib.Path(sys.argv[1]).write_text(s.replace(mark,'#ifdef HGAOVL_PRETRAINING_TEACHER\n'+line+'\n#endif\n'+mark))
PY
g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic -DHGAOVL_PRETRAINING_TEACHER -I"$PWD" -I"$P/dual" -I"$P/third_ledger" -I"$P/c43/native_headers" -I"$P/cooperative_learning" -I"$P/route_connection" -I"$P/advanced_sources" -I"$A/native_passage_structural_policy_connection" -I"$A/received_lifecycle_connection_20261210" "$scratch/engine.cpp" sequence_received.cpp e07_features.o e07_geometry.o e07_tail.o indicator_range05.o -L"$PWD" -l:transition_received.so -l:v6_geometry.so -l:v6_policy.so -l:v7_geometry.so -l:v7_policy.so -l:v8_scan.so -l:v8_router.so -l:v8_experts.so -l:v9_scan.so -l:v10_scan.so -l:v11_scan.so -Wl,-rpath,'$ORIGIN' -o "$scratch/engine.so"
nm -D "$scratch/engine.so" > "$scratch/symbols"
grep ' T hg_range05_pretraining_reference_bind$' "$scratch/symbols"
! grep -E ' T (hg_range05_full_bind(_with_reference)?|hg_aovl_v6_enable_source_state_replay)$' "$scratch/symbols"
mv "$scratch/engine.so" engine_aovl_pretraining_teacher.so

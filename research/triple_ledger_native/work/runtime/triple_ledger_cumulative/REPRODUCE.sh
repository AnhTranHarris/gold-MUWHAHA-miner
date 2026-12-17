#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export AOVL_V2_SOURCE="$PWD/original_v2"
P="$PWD/parent"; A="$PWD/addenda/advanced_sources/advisers"
g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic transition_received.cpp -o transition_received.so
g++ -O2 -std=c++17 original_v5/transition.cpp -o transition_original
for n in v7_geometry v7_policy; do g++ -O2 -std=c++17 -shared -fPIC "$n.cpp" -o "$n.so"; done
for n in geometry router; do g++ -O2 -std=c++17 "v7_${n}_original.cpp" -o "v7_${n}_original"; done
g++ -O2 -std=c++17 -shared -fPIC v6_geometry.cpp -o v6_geometry.so
g++ -O2 -std=c++17 -shared -fPIC v6_policy.cpp -o v6_policy.so
g++ -O2 -std=c++17 original_v6/decision.cpp -o v6_geometry_original
for n in v8_scan v8_router v8_experts; do g++ -O2 -std=c++17 -shared -fPIC "$n.cpp" -o "$n.so"; done
g++ -O2 -std=c++17 v8_scan_original.cpp -o v8_scan_original
g++ -O2 -std=c++17 v9_scan_original.cpp -o v9_scan_original
g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic v9_scan.cpp -o v9_scan.so
g++ -O2 -std=c++17 -shared -fPIC -Wl,-Bsymbolic -I"$PWD" -I"$P/dual" -I"$P/third_ledger" -I"$P/c43/native_headers" -I"$P/cooperative_learning" -I"$P/route_connection" -I"$P/advanced_sources" -I"$A/native_passage_structural_policy_connection" -I"$A/received_lifecycle_connection_20261210" engine_aovl.cpp sequence_received.cpp -L"$PWD" -l:transition_received.so -l:v6_geometry.so -l:v6_policy.so -l:v7_geometry.so -l:v7_policy.so -l:v8_scan.so -l:v8_router.so -l:v8_experts.so -l:v9_scan.so -Wl,-rpath,'$ORIGIN' -o engine_aovl.so
g++ -O2 -std=c++17 scan_original.cpp -o scan_original
g++ -O2 -std=c++17 -shared -fPIC scan_r1_received.cpp -o scan_r1_received.so
g++ -O2 -std=c++17 -shared -fPIC scan_r2_received.cpp -o scan_r2_received.so
(cd original_v1 && python -m pytest -q)
python run_native.py v1
python run_native.py r1
python run_native.py r2
python run_native.py r3
python run_native.py r4
python run_native.py r5a
python r5_fit_contract.py > r5a_fit_receipt.json
python run_native.py r5b
python -c 'import json; from pathlib import Path; from r5_fit_contract import bind; print(json.dumps(bind(Path.cwd(),True),indent=2))' > r5b_fit_receipt.json
python run_native.py r5cde
python -c 'import json; from pathlib import Path; from r5_fit_contract import bind; print(json.dumps(bind(Path.cwd(),True,True),indent=2))' > r5e_fit_receipt.json
python run_native.py v4
g++ -O2 -std=c++17 original_v5/sequence.cpp -o sequence_original
g++ -O2 -std=c++17 -shared -fPIC sequence_received.cpp -o sequence_received.so
python run_native.py v5

python run_native.py v5full

python run_native.py v6

python test_v7_month_carry.py
python run_native.py v7

python test_v8_month_carry.py
python focused_v8.py v8

python focused_v9.py v8
python test_v9_month_fixtures.py
python test_v9_fit_contract.py
python focused_v10.py v8
python test_v10_month_fixtures.py
python test_v10_fit_contract.py
python focused_v11.py v8
python test_v11_month_fixtures.py
python test_v11_fit_contract.py
python focused_v11_event.py v8
python test_v11_event_month_fixtures.py

./build_v12.sh
g++ -O2 -std=c++17 -shared -fPIC v12_fixture_native.cpp -o v12_fixture_native.so
python focused_v12.py v8
python test_v12_month_fixtures.py
python test_v12_nondefault.py

./build_v13.sh
python focused_v13.py v8
python v13_capture_parent_fixture.py
python test_v13_month_fixtures.py
python test_v13_router_nondefault.py

./build_v14.sh
python focused_v14.py v8
python test_v14_month_fixtures.py
python test_v14_fit_contract.py

./build_v15.sh
python focused_v15.py v8
python test_v15_month_fixtures.py
python test_v15_fit_contract.py

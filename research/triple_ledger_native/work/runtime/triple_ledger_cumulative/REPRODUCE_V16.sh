#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Parent dependencies, original source ZIPs and quote inputs as documented in inherited README/REPRODUCE.sh.
./build_v16.sh
python prepare_v16_fixture.py
python verify_v16_archive_union.py
V16_NATIVE_UNION=1 python focused_v16.py v8
cp v16_receipt.json v16_native_union_receipt.json
python focused_v16.py v8
cp v16_receipt.json v16_archive_final_receipt.json
python test_v16_frozen.py
python test_v16_source_streams.py

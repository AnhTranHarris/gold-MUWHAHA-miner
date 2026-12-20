#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
cd "$D/../native_trailing"
root="$(realpath "${1:?runtime path}")"
offset="${2:-5015135}"; n="${3:-90000}"; stem="${4:-active90k}"; batch="${5:-4096}"; active="${6:-1}"
lgb="$(python -c 'import lightgbm,pathlib; print(next(pathlib.Path(lightgbm.__file__).parent.rglob("lib_lightgbm.so")))')"
"$D/driver" "$root/../tl_range05_scratch/raw/month09.bin" "$offset" "$n" "$root/engine_native_trailing_rolling.so" ../native_execution/tl_directional_native/original_models ../native_execution/tl_directional_native/four.bin ../joined/projection.bin "$stem" "$batch" ../tl_native_source_routes/source_packet.so ../tl_native_source_routes/compiled_bank.bin 9 ../native_lifecycle/hft_9.bin "$root/original_plerci" "$lgb" ../native_protection/protection_9.bin "$root/original_plerci/session_windows_2026.csv" "$active" "${7:-0}"

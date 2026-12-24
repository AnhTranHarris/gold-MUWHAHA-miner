#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
R="$(realpath "${1:?runtime}")"
scratch=$(mktemp -d)
python "$D/install_owner.py" "$R" "$scratch/overlay"
python "$D/../whole_engine_bounded/install_pair_memory.py" "$scratch/overlay"
restore(){
 while IFS= read -r rel; do
   if [[ -e "$scratch/original/$rel" ]]; then cp "$scratch/original/$rel" "$R/$rel";else rm -f "$R/$rel";fi
 done < "$scratch/paths"
 for name in engine_aovl_event_policy.so engine_native_trailing.so; do
   if [[ -e "$scratch/$name" ]];then mv "$scratch/$name" "$R/$name";fi
 done
 rm -rf "$scratch"
}
(cd "$scratch/overlay";find . -type f |sort) > "$scratch/paths"
trap restore EXIT
while IFS= read -r rel; do
 if [[ -e "$R/$rel" ]];then mkdir -p "$scratch/original/$(dirname "$rel")";cp "$R/$rel" "$scratch/original/$rel";fi
 cp "$scratch/overlay/$rel" "$R/$rel"
done < "$scratch/paths"
for name in engine_aovl_event_policy.so engine_native_trailing.so;do cp "$R/$name" "$scratch/$name";done
bash "$D/../event_policy_plane/build.sh" "$R"
mv "$R/engine_aovl_event_policy.so" "$R/engine_aovl_single_owner.so"
python "$D/../native_trailing/build.py" "$R"
mv "$R/engine_native_trailing.so" "$R/engine_native_trailing_owner.so"

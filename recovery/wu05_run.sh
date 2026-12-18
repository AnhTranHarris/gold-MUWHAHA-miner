#!/bin/bash
set -euo pipefail
export TL_WARM_STAGE=rolling_delivery TL_HFT_CANONICAL_MENU=1 TL_HFT_SHARE_LIVE=1 TL_RESEARCH_SPOOL=1 TL_BOUNDED_FINAL=1 TL_MENU_EFFICIENT=1 TL_MENU_BOUNDED=1 TL_MENU_REPORT_CACHE=1 TL_RECIPIENT_BATCH=1 TL_SURFACE_COOP=1 TL_HAZARD_COOP=1
W=work/lifecycle_population/warm_lifecycle
name=$1; month=${2:-8}; count=${3:-30000}
shift
# additional flags are supplied through environment
TIMEFORMAT="%R %U %S"; { time bash "$W/launch.sh" --month "$month" --engineering-prefix "$count" --out "$PWD/$W/$name" > "recovery/$name.log" 2>&1; } 2> "recovery/$name.time"

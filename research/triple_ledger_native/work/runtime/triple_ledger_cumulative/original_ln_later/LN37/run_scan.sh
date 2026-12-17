#!/bin/bash
set -euo pipefail
for m in {01..09}; do echo "$m"; /tmp/ln37/scan /tmp/ln35/month$m.bin /tmp/ln36/query$m.bin /tmp/ln37/imp$m.bin; done

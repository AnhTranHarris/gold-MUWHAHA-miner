#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Prerequisite pinned sources and existing raw/feature/entry caches: README and SOURCE_LOCK.
python prepare.py
g++ -O3 -std=c++17 original_structural_stream.cpp -o /tmp/hg43/structural
/tmp/hg43/structural /tmp/hg_entryfix/raw/month04.bin /tmp/hg43/structural4.bin 7831685 100000
python restore_v12.py
python assemble_advice.py
python - <<'PY'
import numpy as np
h=np.load('/tmp/hg31/restore/entry_handoff_04.npz');q=np.memmap('/tmp/hg_entryfix/raw/month04.bin',dtype=[('t','i8'),('b','i4'),('a','i4')],mode='r');f=h['f'];r=np.zeros(len(f),dtype=[('dt','i8'),('t','i8'),('f','i4'),('rest','i4',(7,))]);assert r.dtype.itemsize==48;r['dt']=q['t'][f-1];r['t']=q['t'][f];r['f']=f;r.tofile('/tmp/hg43/topology_rows.bin')
PY
g++ -O3 -std=c++17 original/AOVL30_v15/topology.cpp -o /tmp/hg43/topology
/tmp/hg43/topology /tmp/hg43/topology_rows.bin /tmp/hg_entryfix/raw/month04.bin /tmp/hg43/topology_reference.bin
g++ -O3 -std=c++17 -shared -fPIC -Wl,-Bsymbolic -Inative_headers engine_stage43.cpp -o engine_stage43.so
g++ -O3 -std=c++17 -shared -fPIC -Wl,-Bsymbolic -Inative_headers engine.cpp -o engine.so
# Run only needed configurations; native controls must match before accepting any new evidence.

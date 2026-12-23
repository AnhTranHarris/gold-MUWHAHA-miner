"""Compile actual predecessor and candidate sensor definitions into an independent QC executable.
No runtime fit, replay optimization, or alternate production code."""
from pathlib import Path
import subprocess,sys
old,new,tape=map(Path,sys.argv[1:4])
root=Path(__file__).resolve().parent
out=Path('sensor_qc_generated.cpp').resolve()
base=['#include <bits/stdc++.h>','#include "rolling_market.hpp"','#include "finite_market.hpp"','struct Q {int64_t t;int32_t b,a;};','inline int aovl_source_month(int64_t){return 8;}','#include "source_quote_view.hpp"']
spec=[(12,'bounded_memory/native_overlay/v12_received.hpp','struct Grade'),(13,'bounded_memory/native_overlay/v13_received.hpp','using StaticFn'),(14,'native_v1415_owner/v14_received.hpp','using StaticFn'),(19,'cooperative_event_owner/v19_received.hpp','constexpr int WIDTH'),(20,'cooperative_event_owner/v20_received.hpp','struct Stat'),(21,'cooperative_event_owner/v21_received.hpp','using FrameFn')]
for bundle,prefix in ((old,'legacy'),(new,'rolling')):
 for v,rel,stop in spec:
  s=(bundle/'lineage'/rel).read_text();a=s.index(f'namespace hgaovl{v}');b=s.index(stop,a)
  base.append(s[a:b].replace('hgaovl',prefix)+'\n}')
base.append((root/'sensor_qc_main.inc').read_text());out.write_text('\n'.join(base))
exe=out.with_suffix('')
subprocess.run(['g++','-O2','-std=c++17','-ffp-contract=off','-I'+str(root),'-I'+str(new/'lineage/finite_policy_owner'),'-I'+str(new/'lineage/shared_source_plane'),str(out),'-o',str(exe)],check=True)
subprocess.run([str(exe),str(tape)],check=True)
out.unlink();exe.unlink()

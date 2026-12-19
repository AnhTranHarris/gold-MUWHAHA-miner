"""Compile a disposable source overlay; protected WU40/WU44 artifacts untouched."""
from pathlib import Path
import subprocess,shlex,sys,os
w=Path(__file__).resolve().parent;old=w/'native_overlay_wu40';p=w/'native_overlay_wu49';c=w/'c42_overlay_wu40'
p.mkdir(exist_ok=True)
for f in old.iterdir():
 d=p/f.name
 if not d.exists() and not d.is_symlink():d.symlink_to(f,target_is_directory=f.is_dir())
def patch(n,changes):
 src=old/f'v{n}_received.hpp';dst=p/src.name;s=src.read_text()
 for a,b in changes:
  if s.count(a)!=1:raise RuntimeError((n,a,s.count(a)))
  s=s.replace(a,b,1)
 if dst.is_symlink():dst.unlink()
 dst.write_text(s)
def gate(expr):
 return 'if(tlwake::run(pending,'+expr+'))'
def t(lag,shift=1,strict=False):
 return f'tlwake::crossed(pending,q,j,{lag},{shift},{str(strict).lower()})'
a='for(auto it=pending.begin();it!=pending.end();){auto &r=records.at(*it);'
patch(12,[(a,gate('j<=0||aovl_source_month(q[j-1].t)!=month||pending.count(j-1)||'+t(32000))+a)])
a='for(auto it=pending.begin();it!=pending.end();){auto&r=rows.at(*it);if(r.f>=0'
patch(13,[(a,gate(t(32000)+'||'+t(35000,1,True)+'||'+t(36000,0,True))+a)])
for n,lag,x in [(14,64000,t(32000)),(15,125000,t(32000)+'||'+t(35000,0,True)),(16,125000,t(32000)),(17,125000,t(32000))]:
 a='for(int d:pending){auto&r=rows.at(d);'
 b='for(auto it=pending.begin();it!=pending.end();){auto&r=rows.at(*it);'
 y=t(lag,1 if n==14 else 0,True)
 patch(n,[(a,gate(x)+a),(b,gate(y)+b)])
a='for(auto it=pending.begin();it!=pending.end();){auto&r=rows.at(*it);auto p=parent.source_frame(r.d);'
patch(18,[(a,gate(t(32000))+a)])
# V19 single-stage maturity is monotone in chronological row/fill order.
a='if(q[j].t<q[r.f].t+32000){++it;continue;}'
patch(19,[(a,'if(q[j].t<q[r.f].t+32000)break;')])
out=w/'generated_wu49.cpp';s=(w/'generated_wu40.cpp').read_text()
needle='#include "source_month.hpp"'
assert s.count(needle)==1;s=s.replace(needle,needle+'\n#include "wu49_deadline.hpp"')
needle='extern "C" int hg_wu40_stats(void*p,uint64_t*out){'
assert s.count(needle)==1;s=s.replace(needle,'''extern "C" int hg_wu49_stats(uint64_t*out){if(!out)return 0;out[0]=tlwake::checks;out[1]=tlwake::skipped_passes;out[2]=tlwake::avoided_visits;return 1;}
'''+needle)
out.write_text(s)
cmd=next(l for l in (old/'build_h06r4r_event_engine.sh').read_text().splitlines() if l.startswith('g++ '))
cmd=cmd.replace('g++ -O2','g++ -O3 -march=native -fno-fast-math -ffp-contract=off').replace('-std=c++17','-std=c++17 -I'+shlex.quote(str(c))).replace('"$scratch/engine.cpp"',shlex.quote(str(out))).replace('"$scratch/engine.so"',shlex.quote(str(w/'engine_wu49_frontier.so')))+' -lz -lcrypto'
subprocess.run(['bash','-c','P="$PWD/parent"; A="$PWD/addenda/advanced_sources/advisers"; '+cmd],cwd=p,check=True)

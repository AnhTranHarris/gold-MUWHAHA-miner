"""Keep every V19/20/21 specialist output; eliminate unneeded record relocation."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
P=Path(sys.argv[1])
(P/'record_blocks.hpp').write_text((D/'record_blocks.hpp').read_text())
def one(s,a,b):
    if s.count(a)!=1: raise RuntimeError((a,s.count(a)))
    return s.replace(a,b,1)
for v in (19,20,21):
    f=P/f'v{v}_received.hpp';s=f.read_text()
    s=one(s,'#pragma once','#pragma once\n#include "record_blocks.hpp"')
    s=one(s,'vector<Record> rows;' if v==19 else 'vector<Record>rows;', 'tlreceived::Blocks<Record> rows;')
    s=one(s,'Record r;', 'auto& r=rows.prepare();')
    s=one(s,'rows.push_back(move(r));','rows.commit();')
    # Do not reuse distinct origin fields, only quote-local geometry.
    if v==19:
        s=one(s,'FrameFn frame=nullptr;','FrameFn frame=nullptr;int geometry_d=-1;array<float,64> geometry{};')
        s=one(s,'void reset_month(int j,int m){start=j;','void reset_month(int j,int m){geometry_d=-1;start=j;')
        s=one(s,'float*p=x.data();double mid=(v.b+v.a)/2.;for(auto&b:bar)b.emit(p,mid);for(auto&f:flow)f.emit(p);',
              'if(geometry_d!=d){float*gp=geometry.data();double mid=(v.b+v.a)/2.;for(auto&b:bar)b.emit(gp,mid);for(auto&f:flow)f.emit(gp);if(gp!=geometry.data()+64)throw logic_error("V19 geometry width");geometry_d=d;}copy(geometry.begin(),geometry.end(),x.begin());float*p=x.data()+64;')
    f.unlink();f.write_text(s)

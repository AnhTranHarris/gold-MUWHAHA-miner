"""Overlay the authenticated generated native source with bounded record ownership.
Do not run against the protected inherited root; this requires a private generated stage.
"""
from pathlib import Path
import sys,re,hashlib
stage=Path(sys.argv[1]);final=Path(sys.argv[2])
H=stage/'aovl_native.hpp';s=(final/'aovl_native.hpp').read_text()
assert hashlib.sha256(H.read_bytes()).hexdigest()==(Path(__file__).resolve().parent.parent/'historical_independence/parent_header.sha256').read_text().strip()
for v in range(13,17):
    decl=f'std::vector<int64_t> v{v}_inputs,v{v}_own;std::array<std::array<std::vector<int64_t>,2>,3> v{v}_incoming;'
    assert s.count(decl)==1
    s=s.replace(decl,'')
    # Each legal lane had the same identity mapping 0..count-1, no per-lane
    # transformation. Keep recipient authorization, remove duplicated vectors.
    a=s.index(f' template<class Students> void publish_v{v}(');b=s.index('\n',a)
    s=s[:a]+f' template<class Students> void publish_v{v}(Students&){{if(v{v}.enabled()){{v{v}_published=v{v}.count(false);v{v}_matured=v{v}.count(true);}}}}'+s[b:]
    a=s.index(f' template<class Students> size_t v{v}_count(');b=s.index('\n',a)
    x=s[a:b];prefix=x[:x.index('auto&l=')];s=s[:a]+prefix+f'return v{v}.count(t!=-2);}}'+s[b:]
    a=s.index(f' template<class Students> bool v{v}_read(');b=s.index('\n',a)
    x=s[a:b];x=x.replace('auto&l=ss[r].aovl_source.sides[s];','')
    old=f'(t==-2?l.v{v}_inputs:t==-1?l.v{v}_own:l.v{v}_incoming[t][ts])[k]'
    assert x.count(old)==1
    s=s[:a]+x.replace(old,'k')+s[b:]
    assert not re.search(rf'v{v}_(inputs|own|incoming)',s)
H.write_text(s)
for n in ('catalog.hpp','window.hpp'):(stage/n).write_bytes((final/n).read_bytes())
# One shared window type; IDs preserve monotonic public ordinal semantics.
(stage/'native_retention.hpp').write_text('''#pragma once
#include <deque>
#include <cstdio>
#include <cstdlib>
#include <algorithm>
struct TLRetainedOrdinals {
 std::deque<int> ids;size_t first=0,total=0;
 size_t size()const{return total;}
 void push_back(int d){ids.push_back(d);++total;}
 bool valid(size_t k)const{return k>=first&&k<total;}
 int operator[](size_t k)const{return ids.at(k-first);}
 template<class Map>void retire(const Map& rows){while(!ids.empty()&&!rows.count(ids.front())){ids.pop_front();++first;}}
};
''')
for v in range(12,17):
    f=stage/f'v{v}_received.hpp';s=f.read_text();s=s.replace('#pragma once','#pragma once\n#include "native_retention.hpp"',1)
    store='records' if v==12 else 'rows'
    anchor='class Connection {' if v==12 else 'class Connection{';assert s.count(anchor)==1
    s=s.replace(anchor,anchor+'\n size_t retention_peak=0,retention_retired=0;int64_t retention_frontier=-1;\n')
    # Separate the input visibility horizon and the teacher-delivery horizon.
    # A V15/V16 counterfactual matures at 125s: aging its evidence from the
    # original decision would prevent strict post-maturity recipient reads.
    maturity={12:'teacher',13:'neighbor',14:'shadow',15:'counter',16:'counter'}[v]
    marker='received=j;int month=' if v==12 else 'received=j;'
    x=f'received=j;retention_frontier=q[j].t;retention_peak=std::max(retention_peak,{store}.size());bool retired_this=false;while(!{store}.empty()){{auto it={store}.begin();if(it->second.dt>=retention_frontier-120000||pending.count(it->first))break;int final=it->second.{maturity};if(final>=0&&q[final].t>=retention_frontier-120000)break;{store}.erase(it);++retention_retired;retired_this=true;}}'
    if v==12:x+='int month='
    else:x+='if(retired_this){inputs.retire(rows);own.retire(rows);}'
    assert s.count(marker)==1,(v,marker,s.count(marker))
    s=s.replace(marker,x)
    if v>=13:
        assert s.count('vector<int> inputs,own;')==1 or s.count('vector<int>inputs,own;')==1
        s=s.replace('vector<int> inputs,own;','TLRetainedOrdinals inputs,own;').replace('vector<int>inputs,own;','TLRetainedOrdinals inputs,own;')
        old='auto&r=rows.at((maturity?own:inputs)[k]);'
        assert s.count(old)==1
        s=s.replace(old,'const auto&idx=maturity?own:inputs;if(!idx.valid(k))return false;auto it=rows.find(idx[k]);if(it==rows.end())return false;auto&r=it->second;if(!maturity&&r.dt<retention_frontier-120000)return false;')
        s=re.sub(r' const vector<int>&ordinals\(bool matured\)const\{return matured\?own:inputs;\}', '',s)
    if v==12:
        old='auto&r=it->second;m[0]=r.decision;'
        assert s.count(old)==1
        s=s.replace(old,'auto&r=it->second;if(r.dt<retention_frontier-120000&&r.fill!=c)return false;m[0]=r.decision;')
    # Telemetry only, does not retain historical observations.
    a=s.index('public:',s.index(anchor))+len('public:')
    s=s[:a]+f'\n ~Connection(){{if(std::getenv("TL_NATIVE_RETENTION_REPORT"))std::fprintf(stderr,"NATIVE_RETENTION V{v} peak=%zu retired=%zu live=%zu\\n",std::max(retention_peak,{store}.size()),retention_retired,{store}.size());}}'+s[a:]
    f.write_text(s)

"""Fail-closed private overlay of the pinned shared-evidence parent."""
from pathlib import Path
import hashlib,sys,re
D=Path(__file__).resolve().parent
def main(parent,dest):
    parent=Path(parent);dest=Path(dest);dest.mkdir(parents=True,exist_ok=True)
    p=parent/'aovl_native.hpp';s=p.read_text()
    expected=(D/'parent_header.sha256').read_text().strip()
    if hashlib.sha256(p.read_bytes()).hexdigest()!=expected:raise RuntimeError('parent header mismatch')
    a=s.index(' template<class Parent,class Stat>struct SourcePrefix{')
    b=s.index(' template<int M,int R,int S,int Y,int E',a)
    s=s[:a]+""" tlhistorical::Recent recent_sources;
 struct RecentScratch {
  std::vector<V6Row> rows;std::vector<int32_t> parent9,paths;
  std::vector<double> stat9;std::vector<float> parent,stat;
 } recent_scratch;
"""+s[b:]
    # Remove all previous-prefix fallback implementations, not merely dispatch.
    for v in (9,10,11):
        a=s.index(f' void compute_v{v}_earlier(');b=s.index('\n }',a)+3
        f=s[a:b].replace(f'compute_v{v}_earlier(',f'compute_v{v}(',1)
        f=f.replace('{\n',f'{{auto timing=profiling.time({v-3});\n',1)
        # One reusable scratch packet per connection; separate policy values
        # are preserved, but no repeated heap allocation for each frontier.
        if v==9:
            f=f.replace('std::vector<V6Row> rows;std::vector<int32_t> parent,paths;std::vector<double> stat;',
                        'auto&rows=recent_scratch.rows;auto&parent=recent_scratch.parent9;auto&paths=recent_scratch.paths;auto&stat=recent_scratch.stat9;rows.clear();parent.clear();paths.clear();stat.clear();')
        else:
            f=f.replace('std::vector<V6Row>rows;std::vector<float>parent,stat;',
                        'auto&rows=recent_scratch.rows;auto&parent=recent_scratch.parent;auto&stat=recent_scratch.stat;rows.clear();parent.clear();stat.clear();')
        # Every source family sees the same recent ordered identities, without
        # probing earlier archive rows or a separate monthly history.
        f=f.replace('rows.reserve(probes.size()+1);','').replace('parent.reserve(2*(probes.size()+1));','').replace('paths.reserve(8*(probes.size()+1));','').replace('stat.reserve(40*(probes.size()+1));','').replace('parent.reserve(4*(probes.size()+1));','').replace('if(m>1)stat.reserve(244*(probes.size()+1));','').replace('parent.reserve(10*(probes.size()+1));','').replace('if(m>1)stat.reserve(32*(probes.size()+1));','').replace('int last=-1;','')
        x=f.index('  for(auto&p:probes)');y=f.index('\n',x)
        line=f[x:y];i=line.index('if(p.v');j=line.index('add(p.decision')
        f=f[:x]+f'  recent_sources.each(q,d,probes,[&](const auto&p){{if(aovl_source_month(q[p.decision].t)!=month)return false;{line[i:j]}{line[j:-1]}return true;}});'+f[y:]
        # V9-V11 must use an approved bound catalog, not calendar-fold fallback.
        f=f.replace('aovl_source_month(q[d].t)','strict_source_bundle(q[d].t)')
        s=s[:a]+s[b:]
        a=s.index(f' void compute_v{v}(');b=s.index('\n }',a)+3
        s=s[:a]+f+s[b:]
    # Native V11 event union has its own ascending delta stream. Delete the
    # obsolete full archive compatibility route, require native binding.
    a=s.index(' void event_union_reference(');b=s.index(' void event_union_packet(',a)
    s=s[:a]+s[b:]
    old='if(std::getenv("TL_EVENT_UNION_NATIVE"))event_union_packet(q,d,now,event,out);else event_union_reference(q,d,now,event,out);'
    if s.count(old)!=1:raise RuntimeError('V11 union dispatch mismatch')
    s=s.replace(old,'if(!std::getenv("TL_EVENT_UNION_NATIVE"))throw std::logic_error("native union binding required");event_union_packet(q,d,now,event,out);')
    anchor='#include "source_month.hpp"'
    assert s.count(anchor)==1
    s=s.replace(anchor,anchor+'\n#include "window.hpp"\n#include "catalog.hpp"')

    assert not re.search(r'compute_v(?:9|10|11)_earlier|prefix(?:9|10|11)\.',s)
    (dest/'aovl_native.hpp').write_text(s);(dest/'window.hpp').write_bytes((D/'window.hpp').read_bytes());(dest/'catalog.hpp').write_bytes((D/'catalog.hpp').read_bytes())
if __name__=='__main__':main(*sys.argv[1:])

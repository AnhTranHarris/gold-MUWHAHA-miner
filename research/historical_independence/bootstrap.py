"""Bind the authenticated catalog before quote-zero feature bootstrap.
No calendar fallback, no model substitution or relaxation of causal availability.
"""
from pathlib import Path
import sys

def install(stage):
    p=Path(stage)/"engine_aovl.cpp"
    s=p.read_text()
    def replace(old,new):
        nonlocal s
        if s.count(old)!=1:raise RuntimeError("bootstrap source mismatch: "+old)
        s=s.replace(old,new)
    replace("if(!r.native_forward_schedule||r.next!=r.start_j||r.failed||r.finalized||!r.source_catalog.empty())return 0;",
            "if(r.next!=r.start_j||r.start_j!=1||r.failed||r.finalized)return 0;")
    replace("r.source_catalog=std::move(c);return 1;",
            """if(!r.source_catalog.empty()){
   if(r.source_catalog.size()!=c.size())return 0;
   for(size_t i=0;i<c.size();++i)if(r.source_catalog[i].id!=c[i].id||r.source_catalog[i].available_ms!=c[i].available_ms)return 0;
   return 1;
  }
  r.source_catalog=std::move(c);return 1;""")
    replace("c.bind_r2(f);c.bind_r3(r,e,m);for(int j=0;j<a.start_j;j++)c.observe_probes(a.q,j);return 1;}catch(...){return 0;}",
            'if(a.source_catalog.empty())return 0;hgsource::Scope scope(a.source_catalog);c.bind_r2(f);c.bind_r3(r,e,m);for(int j=0;j<a.start_j;j++)c.observe_probes(a.q,j);return 1;}catch(const std::exception&e){fprintf(stderr,"catalog bootstrap: %s\\n",e.what());return 0;}')
    if p.is_symlink():p.unlink()
    p.write_text(s)

if __name__=="__main__":install(sys.argv[1])

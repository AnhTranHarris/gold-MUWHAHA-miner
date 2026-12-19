"""Exact chronological deadline traversal and optional per-source measurement."""
from pathlib import Path
import sys
P=Path(sys.argv[1])
def edit(name,fn):
 p=P/name;s=p.read_text();t=fn(s)
 if p.is_symlink():p.unlink()
 p.write_text(t)
def one(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b,1)
(P/'wu41_source.hpp').write_text(r'''#pragma once
#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
namespace wu41 {
 // All clocks are received, integral milliseconds. Prior eligible labels have
 // already executed; only the new causal deadline interval remains.
 inline int first_after(const Q*q,int j,int64_t delay,int offset){
  if(j<1)return -1;
  return int(std::upper_bound(q,q+j,q[j-1].t-delay,
    [](int64_t t,const Q&v){return t<v.t;})-q)-offset;
 }
 struct Profile {
  const char*path=std::getenv("TL_WU41_PROFILE_PATH");
  uint64_t ns[16]{},counts[16]{};
  ~Profile(){if(!path)return;auto*f=std::fopen(path,"w");if(!f)return;std::fprintf(f,"{");for(int i=0;i<16;++i)std::fprintf(f,"%s\"%d\":{\"seconds\":%.9f,\"calls\":%llu}",i?",":"",i,ns[i]/1e9,(unsigned long long)counts[i]);std::fprintf(f,"}\n");std::fclose(f);}
 };
 inline Profile profile;
 template<class F>inline void measure(int i,F&&fn){
  if(!profile.path){fn();return;}auto a=std::chrono::steady_clock::now();fn();profile.ns[i]+=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-a).count();++profile.counts[i];
 }
}
''')
for v in (14,15,16,17):
 def patch(s,v=v):
  a='for(int d:pending){auto&r=rows.at(d);if('
  start='wu41::first_after(q,j,32000,1)' if v!=15 else 'std::min(wu41::first_after(q,j,32000,1),wu41::first_after(q,j,35001,0))'
  s=one(s,a,'for(auto wi=pending.lower_bound('+start+');wi!=pending.end();++wi){int d=*wi;auto&r=rows.at(d);if(r.f<0||q[j].t<r.t+32000)break;if(')
  # Counters have a monotone decision/fill clock. An unresolved row with a
  # deadline beyond the current quote bounds all later rows.
  a='for(auto it=pending.begin();it!=pending.end();){auto&r=rows.at(*it);'
  cond='if(r.f<0||q[j].t<=r.t+64000)break;' if v==14 else 'if(q[j].t<=r.dt+125000)break;'
  s=one(s,a,a+cond)
  return s
 edit(f'v{v}_received.hpp',patch)
def v13(s):
 a='for(auto it=pending.begin();it!=pending.end();){auto&r=rows.at(*it);'
 return one(s,a,a+'if(r.f<0||q[j].t<r.t+32000)break;')
edit('v13_received.hpp',v13)
def v18(s):
 a='auto p=parent.source_frame(r.d);if(p&&p->teacher>=0)'
 return one(s,a,'auto p=parent.source_frame(r.d);if(p&&p->teacher<0)break;if(p&&p->teacher>=0)')
edit('v18_received.hpp',v18)
def aovl(s):
 s=one(s,'#include "v11_event_clock.hpp"','#include "wu41_source.hpp"\n#include "v11_event_clock.hpp"')
 items=['v12.observe(q,j)','v13.observe(q,j,nat?0:reason?1:2,v12)','v14.observe(q,j,v13)','v15.observe(q,j,v14,v13)','v16_observe(q,j)','v17.observe(q,j,v14,v16)','v18.observe(q,j,v17)','v19.observe(q,j,v17)','v20.observe(q,j,v19,v17)','v21.observe(q,j,v20,v17,v18)','advance_transitions(q,j)','finalize_source_frames(q,j)']
 for i,a in enumerate(items):
  s=one(s,a+';',f'wu41::measure({i},[&]{{{a};}});')
 # Event source source-probes total, excluding publish, includes nested timers.
 s=one(s,'observe_probes(q,j);publish_events(students);','wu41::measure(12,[&]{observe_probes(q,j);});wu41::measure(13,[&]{publish_events(students);')
 s=one(s,'publish_v21(students);\n source_received=j;','publish_v21(students);});\n source_received=j;')
 return s
edit('aovl_native.hpp',aovl)

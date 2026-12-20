from pathlib import Path
import sys,subprocess
r=Path(sys.argv[1]);o=Path(sys.argv[2]);here=Path(__file__).resolve().parent
subprocess.run([sys.executable,str(here.parent/'resident_inference/generate.py'),str(r),str(o)],check=True)
subprocess.run([sys.executable,str(here/'generate_steps.py'),str(r),str(here/'source_policy.hpp')],check=True)
p=o/'aovl_native.hpp';s=p.read_text()
s=s.replace('#include <map>','#include <map>\n#include <memory>\n#include <type_traits>\n#include <cstdio>\n#include <cstdlib>')
# Put the generated namespace inside hgaovl after the shared packet layouts,
# not inside Connection. Standard headers are provided outside the namespace.
a=s.index('using V6Feature') if 'using V6Feature' in s else s.index('struct V6Feature')
a=s.index('\n',a)
s=s[:a]+ '\n#include "source_policy.hpp"'+s[a:]
# Original methods retained as protected QC / fallback. Current prediction
# and prior-event ingestion are separate transactions.
s=s.replace('void compute_v7(const Q*q','void compute_v7_reference(const Q*q',1).replace('void compute_v8(const Q*q','void compute_v8_reference(const Q*q',1)
a=s.index(' void compute_v6(const Q*q')
b=s.index(' void v6_policy(',a)
old=s[a:b].replace('compute_v6(','compute_v6_reference(',1)
s=s[:a]+old+'''
 using FastPlane=tl_event_policy::Plane;using FastInput=tl_event_policy::Input;
 tl_event_policy::PlaneHolder source_plane;FastInput current_source{};bool source_fast=false;
 uint64_t source_checks[3]{},source_fallback=0;
 bool source_check()const{static const bool check=std::getenv("TL_EVENT_POLICY_CHECK")!=nullptr;return check;}
 static FastInput base_input(const Q*q,int d,int f,const V6&x,size_t id=0){
  FastInput a{};a.id=id;a.row.dt=q[d].t;a.row.t=f>d&&f!=d+1?q[f].t:a.row.dt;a.row.f=f;a.row.base_side=x[443]>.5;
  for(int k=0;k<12;k++)a.row.p[k]=x[443+k];for(int k=0;k<5;k++)a.row.g[k]=int(x[455+k]);for(int k=0;k<54;k++)a.f.x[k]=x[389+k];return a;
 }
 static void input7(FastInput&a,const V7&v,const float*pp){
  for(int mode=0;mode<2;mode++){for(int k=0;k<14;k++)a.h[mode].p[k]=v[278+14*mode+k];int k=mode?8:10;a.par7[mode]={int(pp[4*k]),pp[4*k+1],pp[4*k+2],pp[4*k+3]};}
 }
 static void input8(FastInput&a,const V8&v,const float*pp){
  for(int k=0;k<72;k++)a.geo.f[k]=v[k];
  for(int md=0;md<2;md++){int off=211*md;for(int k=0;k<12;k++)a.p8[md].p[k]=v[off+187+k];int ids[]={3,0,1,6};for(int k=0;k<4;k++){int j=4*(12*md+ids[k]);a.par8[md][k]={int(pp[j]),pp[j+1],pp[j+2],pp[j+3]};}
   for(int k=0;k<2;k++){a.robust[md][k]=v[off+203+k];a.score[md][k]=v[off+205+k];a.side[md][k]=v[off+207+k];a.threshold[md][k]=v[off+209+k];}}
 }
 void source_compare(int family,const float*x,const double*y,int n){
  for(int k=0;k<n;k++){if(x[k]!=float(y[k])){fprintf(stderr,"event policy V%d field %d got %.12g expected %.12g\\n",family+6,k,float(y[k]),x[k]);throw std::logic_error("event policy exact parity");}source_checks[family]++;}
 }
 void compute_v6(const Q*q,int d,const R2&x,const V5&v,V6&out){
  if(!v7||!v8||!v6_source_state_replay)return compute_v6_reference(q,d,x,v,out);
  if(!source_plane)source_plane=std::make_unique<FastPlane>();
  auto make=[&](size_t i){const auto&p=probes[i];auto a=base_input(q,p.decision,p.fill,p.v6,i);a.row.t=q[p.fill].t;input7(a,p.v7,p.v6_final.data());input8(a,p.v8,p.v7_final.data());return a;};
  auto label=[&](size_t i,V6Row&r){const auto&p=probes[i];if(p.v4path.h30>=0&&p.v4path.h30<=d&&r.t+32000<=q[d].t){r.valid=p.v4path.a30[11];r.y[0]=p.v4path.a30[1];r.y[1]=p.v4path.a30[6];}};
  source_fast=source_plane->begin(d,q[d].t,probes,make,label,v6_threshold);
  if(!source_fast){source_fallback++;return compute_v6_reference(q,d,x,v,out);}
  std::array<float,180>g{};if(aovl6_geometry_received(q,d+1,g.data())!=1||v6(v.data()+132,x.data(),g.data(),out.data())!=1)throw std::logic_error("V6 original features");
  current_source=base_input(q,d,d+1,out);float a[64];source_plane->stage6(current_source,v6_threshold,a);std::copy_n(a,64,out.begin()+460);
  if(source_check()){std::array<float,64>ref{};v6_policy(q,d,d,out,ref);source_compare(0,ref.data(),out.data()+460,64);}
 }
 void compute_v7(const Q*q,int d,const V5&v,const V6&z,V7&out){
  if(!source_fast)return compute_v7_reference(q,d,v,z,out);
  std::array<float,192>geo{};if(aovl7_geometry_received(q,d+1,geo.data())!=1||v7(v.data()+342,z.data(),geo.data(),out.data())!=1)throw std::logic_error("V7 original head binding");
  float p[64];std::copy(z.begin()+460,z.end(),p);input7(current_source,out,p);float a[96];source_plane->stage7(current_source,a);std::copy_n(a,96,out.begin()+314);
  if(source_check()){V7 ref{};compute_v7_reference(q,d,v,z,ref);float r[96];std::copy(ref.begin()+314,ref.end(),r);source_compare(1,r,out.data()+314,96);}
 }
 void compute_v8(const Q*q,int d,const V6&z,const V7&y,V8&out){
  if(!source_fast)return compute_v8_reference(q,d,z,y,out);
  int m=aovl_source_month(q[d].t)%12+1;std::array<float,72>geo{};if(!aovl8_event_received(q,d+1,geo.data())||!v8(m,z.data(),y.data(),geo.data(),out.data()))throw std::logic_error("V8 original source feature");
  float p[96];std::copy(y.begin()+314,y.end(),p);input8(current_source,out,p);float a[96];source_plane->stage8(current_source,a);std::copy_n(a,96,out.begin()+424);source_plane->end();source_fast=false;
  if(source_check()){V8 ref{};compute_v8_reference(q,d,z,y,ref);float r[96];std::copy(ref.begin()+424,ref.end(),r);source_compare(2,r,out.data()+424,96);}
 }
''' + s[b:]
# V11 union: common scheduler transports only newly filled records, plus
# the current preview. Native callback holds independent reservation states.
a=s.index(' void event_union(const Q*q')
b=s.index(' void native_event(',a)
old=s[a:b]
new=old.replace('void event_union(','void event_union_packet(',1).replace('std::vector<EventRow>er;int last=-1;','std::vector<EventRow>er;')
new=new.replace('for(const auto&p:probes){if(p.fill<0||p.fill>d||p.fill==last||aovl_source_month(q[p.decision].t)!=month)continue;last=p.fill;native(p,false);}', 'for(;union_native_cursor<probes.size();union_native_cursor++){const auto&p=probes[union_native_cursor];if(p.fill<0||p.fill>d)break;if(p.fill==union_lastfill||aovl_source_month(q[p.decision].t)!=month)continue;union_lastfill=p.fill;native(p,false);}')
new=new.replace('for(const auto&e:v11_events){if(e.fill<0||e.fill>d||aovl_source_month(q[e.decision].t)!=month)continue;add(e,false);}', 'for(;union_event_cursor<v11_events.size();union_event_cursor++){const auto&e=v11_events[union_event_cursor];if(e.fill<0||e.fill>d)break;if(aovl_source_month(q[e.decision].t)!=month)continue;add(e,false);}')
assert new!=old and 'union_native_cursor++' in new and 'union_event_cursor++' in new
old=old.replace('void event_union(','void event_union_reference(',1)
wrapper=''' size_t union_native_cursor=0,union_event_cursor=0;int union_lastfill=-1;
 void event_union(const Q*q,int d,const Probe*now,const Event*event,V11Union&out){
  if(std::getenv("TL_EVENT_UNION_NATIVE"))event_union_packet(q,d,now,event,out);else event_union_reference(q,d,now,event,out);
 }
'''
s=s[:a]+old+new+wrapper+s[b:]
# receipt as runtime teardown, no reporting inside quote loop.
a=s.index('class Connection {')
s=s[:a]+s[a:].replace('class Connection {','class Connection {\npublic:\n ~Connection(){if(source_plane)fprintf(stderr,"EVENT_POLICY commits=%llu previews=%llu mature=%llu peak_pending=%llu fallback=%llu check6=%llu check7=%llu check8=%llu\\n",(unsigned long long)source_plane->commits,(unsigned long long)source_plane->previews,(unsigned long long)source_plane->matures,(unsigned long long)source_plane->maxpending,(unsigned long long)source_fallback,(unsigned long long)source_checks[0],(unsigned long long)source_checks[1],(unsigned long long)source_checks[2]);}\nprivate:',1)
# Avoid std header inclusion inside project namespace.
h=here/'source_policy.hpp';hs=h.read_text();hs='\n'.join(l for l in hs.splitlines() if not l.startswith('#include '))+'\n';h.write_text(hs)
p.write_text(s)
# V17 regime geometry has a separate legacy 4h raw horizon.
v=o/'v17_received.hpp';vtext=v.read_text();assert vtext.count('W(14400000)')==2
vtext=vtext.replace('W(14400000)','W(std::getenv("TL_GEOMETRY_CAP")&&std::string(std::getenv("TL_GEOMETRY_CAP"))=="1"?3600000:14400000)')
v.write_text(vtext)


"""Generate exact native single-row evaluation from the original V6/V7 policy bodies.
V8 is inherited unchanged. All models, thresholds and source equations retained."""
from pathlib import Path
import sys
P=Path(sys.argv[1]);D=Path(__file__).resolve().parent
def one(s,a,b):
 if s.count(a)!=1:raise RuntimeError((a,s.count(a)))
 return s.replace(a,b,1)
v6=(P/'original_v6/replay.cpp').read_text();stream=(P/'v6_policy.cpp').read_text();v7=(P/'v7_policy.cpp').read_text()
defs=v6[v6.index('struct Row{'):v6.index('vector<Out> replay(')]
# No file loader is executed. One original row step, with maturity dispatched outside.
b=v6[v6.index('double d=2*z.p[0]-1;'):v6.index('out[i]={selected?s:-1')]
b+='return {selected?s:-1,float(d),float(a),float(v)};'
sd=stream[stream.index('constexpr int NF=54;'):stream.index('vector<Out> stream(')]
st=stream[stream.index('auto p0=actualPred(b,z,f[i],0)'):stream.index('o[i]={sel?side:-1')]
st=st.replace('f[i]','f');st+='return {sel?side:-1,float(d),float(a),float(v)};'
vd=v7[v7.index('constexpr int K=14'):v7.index('vector<Out> run(')]
vt=v7[v7.index('int ps=parent[i].side'):v7.index('o[i]={sel?side:-1')]
vt=vt.replace('parent[i]','parent').replace('broad[i]','broad');vt+='return {sel?side:-1,float(d),float(a),float(v)};'
header='#pragma once\n#include <array>\n#include <deque>\n#include <vector>\n#include <cmath>\n#include <algorithm>\n#include <fstream>\n#include <string>\n#include <stdexcept>\nnamespace tlv6 {using namespace std;\n'+defs+sd+'\ninline Out basic_step(Book&book,int64_t*slots,const Row&z,const Policy&p){'+b+'}\ninline Out stream_step(StreamBook&b,int64_t*slots,const Row&z,const Feature&f,int mode){'+st+'}\n}\nnamespace tlv7 {using namespace std;\n'+defs+vd+'\ninline Out step(Memory&b,int64_t*slots,const Row&z,const Heads&f,const Out&parent,const Out&broad,const Policy7&p){'+vt+'}\n}\n'
(P/'tl_v67_steps_generated.hpp').write_text(header)
(P/'v67_delta.hpp').write_text((D/'v67_delta.hpp').read_text())
p=P/'aovl_native.hpp';s=p.read_text()
s=one(s,'#include "v8_delta.hpp"','#include "v8_delta.hpp"\n#include "v67_delta.hpp"')
a='std::shared_ptr<tlv8delta::State> v8_delta;'
s=one(s,a,a+'tlv67delta::Cursor<tlv67delta::State6> delta6;tlv67delta::Cursor<tlv67delta::State7> delta7;')
# Shared witness lookup; same first duplicate fill and current received frontier as original.
helper=r'''
 void policy_label(const Q*q,int d,int fill,int32_t&valid,int32_t*y)const{
  auto it=std::lower_bound(probes.begin(),probes.end(),fill-1,[](const Probe&p,int ordinal){return p.decision<ordinal;});
  if(it==probes.end()||it->fill!=fill||fill>d)throw std::logic_error("policy source witness frontier");
  valid=0;y[0]=y[1]=0;auto&path=it->v4path;
  if(path.h30>=0&&path.h30<=d&&q[fill].t+32000<=q[d].t){valid=path.a30[11];y[0]=path.a30[1];y[1]=path.a30[6];}
 }
'''
# Retain complete original replay for explicit engineering equivalence check.
start=s.index(' void compute_v7(');end=s.index(' static void v7_finalize(',start)
old=s[start:end];assert 'aovl7_policy_received' in old
split=old.index('  std::vector<V6Row>')
ref=' void v7_policy_reference(const Q*q,int d,const V6&z,V7&out){\n'+old[split:]
# existing body includes the complete closing brace
body=old[:split]+r'''
  using tlv67delta::P7;
  auto pack=[&](int dd,int fill,const V6&zz,const V7&vv,const float*parent,bool prior){
   P7 p;p.bundle=aovl_source_month(q[dd].t);auto&r=p.row;
   r.dt=q[dd].t;r.t=prior?q[fill].t:r.dt;r.f=fill;r.base_side=zz[443]>.5;
   for(int k=0;k<12;k++)r.p[k]=zz[443+k];for(int k=0;k<5;k++)r.g[k]=int(zz[455+k]);
   for(int k=0;k<14;k++){p.heads[0].p[k]=vv[278+k];p.heads[1].p[k]=vv[292+k];}
   int ids[]={10,8};for(int m=0;m<2;m++){int k=4*ids[m];p.parent[m]={int(parent[k]),parent[k+1],parent[k+2],parent[k+3]};}return p;
  };
  auto past=[&](const Probe&p){if(p.v6_filled!=p.fill||p.v7_filled!=p.fill)throw std::logic_error("V7 parent fill not received");return pack(p.decision,p.fill,p.v6,p.v7,p.v6_final.data(),true);};
  auto label=[&](int fill,int32_t&valid,int32_t*y){policy_label(q,d,fill,valid,y);};
  auto state=delta7.advance(probes,d,past,[&](auto&ss,const auto&p){ss.step(p,label);});
  std::array<float,64>parent{};std::copy(z.begin()+460,z.end(),parent.begin());auto row=pack(d,d+1,z,out,parent.data(),false);std::array<float,96>result{};
  state->step(row,label,result.data());std::copy(result.begin(),result.end(),out.begin()+314);
  if(const char*check=std::getenv("TL_V67_DELTA_PARITY");check&&check[0]=='1'){V7 oracle=out;v7_policy_reference(q,d,z,oracle);if(std::memcmp(oracle.data()+314,out.data()+314,96*sizeof(double)))throw std::logic_error("V7 delta mismatch at "+std::to_string(d));++delta7.checks;}
  tlv67delta::stats[4]=delta7.calls;tlv67delta::stats[5]=delta7.commits;tlv67delta::stats[6]=delta7.rows;tlv67delta::stats[7]=delta7.checks;
 }
'''
s=s[:start]+helper+ref+body+s[end:]
start=s.index(' void v6_policy(');end=s.index(' bool v6_read(',start)
old=s[start:end];ref=old.replace('void v6_policy(', 'void v6_policy_reference(',1)
body=r'''
 void v6_policy(const Q*q,int d,int frontier,const V6&out,std::array<float,64>&a){
  if(frontier!=d){v6_policy_reference(q,d,frontier,out,a);return;}
  using tlv67delta::P6;
  auto pack=[&](int dd,int fill,const V6&zz,bool prior){
   P6 p;p.bundle=aovl_source_month(q[dd].t);auto&r=p.row;
   r.dt=q[dd].t;r.t=prior?q[fill].t:r.dt;r.f=fill;r.base_side=zz[443]>.5;
   for(int k=0;k<12;k++)r.p[k]=zz[443+k];for(int k=0;k<5;k++)r.g[k]=int(zz[455+k]);for(int k=0;k<54;k++)p.feature.x[k]=zz[389+k];return p;
  };
  auto label=[&](int fill,int32_t&valid,int32_t*y){policy_label(q,d,fill,valid,y);};
  auto state=delta6.advance(probes,d,[&](const Probe&p){return pack(p.decision,p.fill,p.v6,true);},[&](auto&ss,const auto&p){ss.step(p,v6_threshold,v6_source_state_replay,label);});
  state->step(pack(d,d+1,out,false),v6_threshold,v6_source_state_replay,label,a.data());
  if(const char*check=std::getenv("TL_V67_DELTA_PARITY");check&&check[0]=='1'){std::array<float,64>oracle{};v6_policy_reference(q,d,frontier,out,oracle);if(std::memcmp(oracle.data(),a.data(),sizeof(a)))throw std::logic_error("V6 delta mismatch at "+std::to_string(d));++delta6.checks;}
  tlv67delta::stats[0]=delta6.calls;tlv67delta::stats[1]=delta6.commits;tlv67delta::stats[2]=delta6.rows;tlv67delta::stats[3]=delta6.checks;
 }
'''
s=s[:start]+ref+body+s[end:]
p.unlink();p.write_text(s)
e=P/'engine_aovl.cpp';s=e.read_text()+'''
extern "C" int hg_policy_stream_stats(void*p,int64_t*out){if(!p||!out)return 0;for(int k=0;k<8;k++)out[k]=tlv67delta::stats[k];return 1;}
''';e.unlink();e.write_text(s)

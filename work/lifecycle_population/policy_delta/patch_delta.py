"""Derive V8 row-step equations verbatim from the inherited C++ source.
Native source history is visited once. No parameter changes and no fits."""
from pathlib import Path
import sys,hashlib
P=Path(sys.argv[1]);D=Path(__file__).resolve().parent
def one(s,a,b):
 if s.count(a)!=1:raise RuntimeError((a,s.count(a)))
 return s.replace(a,b,1)
def step_source(name):
 src=(P/name).read_text()
 # Preserve original declarations, memory implementations and step arithmetic.
 start=src.index('constexpr int E=9') if 'experts' in name else src.index('struct Pred')
 decl=src[start:src.index('#include "source_month.hpp"')]
 if 'experts' in name:
  decl=one(decl,'int32_t valid,y[2],side;','int32_t valid,y[2],side,f;')
  code=src[src.index('auto&z=r[i];mem.advance(z.dt);'):src.index('}last=result.back();')]
  code=one(code,'auto&z=r[i];','')
  code=one(code,'int s=base[0][i].side;if(s<0)continue;auto&f=p[i].p;','int s=base[0].side;if(s<0)return {-1,0,0,0};auto&f=p.p;')
  code=code.replace('base[k][i]','base[k]')
  code=one(code,'auto&a=x[i].f;','auto&a=x.f;')
  code=one(code,'result[i]={side,float(v),0,0};','Out result{side,float(v),0,0};')
  code=one(code,'side,ctx,adv});','side,z.f,ctx,adv});return result;')
  return 'namespace tlv8experts {\n'+base+decl+'\ninline Out step(Experts&mem,const Row&z,const Pred&p,const Feature&x,const array<Out,4>&base,int m,int variant){'+code+'}\n}\n'
 else:
  code=src[src.index('auto&z=r[i];mem.advance(z.dt);'):src.index('}last=o.back();')]
  code=one(code,'auto&z=r[i];','')
  code=one(code,'if(b[i].side<0)continue;int s=b[i].side;','if(b.side<0)return {-1,0,0,0};int s=b.side;')
  code=one(code,'auto&f=p[i].p;','auto&f=p.p;')
  code=code.replace('policy.kind','kind')
  code=one(code,'o[i]={side,float(score),float(dual),0};','Out result{side,float(score),float(dual),0};')
  code=one(code,'mem.pending.push_back({z,side});','mem.pending.push_back({z,side});return result;')
  return 'namespace tlv8router {\n'+base+decl+'\ninline Out step(Engine&mem,const Row&z,const Pred&p,const Out&b,int m,int kind){'+code+'}\n}\n'
# Reuse original ABI and utility arithmetic with separate namespaces; no executable replay driver.
s=(P/'original_v6/replay.cpp').read_text()
base='using namespace std;\n'+s[s.index('struct Row{'):s.index('constexpr int NG=')]+s[s.index('double val('):s.index('double virtualPrior(')]
(P/'tl_v8_steps_generated.hpp').write_text('#pragma once\n#include <array>\n#include <deque>\n#include <vector>\n#include <cmath>\n#include <algorithm>\n#include <stdexcept>\n'+step_source('v8_router.cpp')+step_source('v8_experts.cpp'))
(P/'v8_delta.hpp').write_text((D/'v8_delta.hpp').read_text())
p=P/'aovl_native.hpp';s=p.read_text()
s=one(s,'#include "observed_received.hpp"','#include "observed_received.hpp"\n#include "v8_delta.hpp"')
mark='std::vector<Probe,tlspool::Allocator<Probe>> probes;'
s=one(s,mark,mark+'std::shared_ptr<tlv8delta::State> v8_delta;size_t v8_cursor=0;int v8_last_fill=-1;')
start=s.index(' void compute_v8(');end=s.index(' static void v8_finalize(',start)
old=s[start:end];head=old[:old.index('  std::vector<V6Row>rows;')]
# Full original policy reference, without repeating the frozen feature callback.
ref=old.replace('void compute_v8(', 'void compute_v8_reference(',1)
ref=ref[:ref.index('  int month=')]+'''  int month=aovl_source_month(q[d].t),m=month%12+1;
'''+ref[ref.index('  std::vector<V6Row>rows;'):]
new=head+r'''
  using tlv8delta::Packet;
  auto pack=[&](int dd,int fill,const V6&zz,const V8&xx,const float*parent,bool prior){
   Packet p;p.bundle=aovl_source_month(q[dd].t);auto&r=p.row;r.dt=q[dd].t;r.t=prior?q[fill].t:r.dt;r.f=fill;r.base_side=zz[443]>.5;
   for(int k=0;k<12;k++)r.p[k]=zz[443+k];for(int k=0;k<5;k++)r.g[k]=int(zz[455+k]);
   for(int k=0;k<72;k++)p.feature.f[k]=xx[k];
   for(int mode=0;mode<2;mode++){
    for(int k=0;k<12;k++)p.head[mode].p[k]=xx[211*mode+187+k];
    int ids[]={3,0,1,6};for(int k=0;k<4;k++){int i=4*(12*mode+ids[k]);p.parents[mode][k]={int(parent[i]),parent[i+1],parent[i+2],parent[i+3]};}
    for(int v=0;v<2;v++){p.score[mode][v]=xx[211*mode+205+v];p.threshold[mode][v]=xx[211*mode+209+v];}
   }return p;
  };
  auto past=[&](const Probe&p){if(p.v7_filled!=p.fill||p.v8_filled!=p.fill)throw std::logic_error("V8 parent fill missing");return pack(p.decision,p.fill,p.v6,p.v8,p.v7_final.data(),true);};
  auto label=[&](int fill,int32_t&valid,int32_t*y){
   auto it=std::lower_bound(probes.begin(),probes.end(),fill-1,[](const Probe&p,int ordinal){return p.decision<ordinal;});
   if(it==probes.end()||it->fill!=fill||fill>d)throw std::logic_error("V8 delta witness frontier");
   valid=0;y[0]=y[1]=0;auto&path=it->v4path;
   if(path.h30>=0&&path.h30<=d&&q[fill].t+32000<=q[d].t){valid=path.a30[11];y[0]=path.a30[1];y[1]=path.a30[6];}
   ++tlv8delta::released_labels;
  };
  if(!v8_delta)v8_delta=std::make_shared<tlv8delta::State>();
  else if(!v8_delta.unique())v8_delta=std::make_shared<tlv8delta::State>(*v8_delta);
  // The quote source can advance one event before the Actual decision. Keep
  // the last fill speculative so d -> d-1 never contaminates the book clock.
  if(v8_last_fill>d)throw std::logic_error("V8 committed frontier reversal");
  for(;v8_cursor<probes.size();++v8_cursor){
   auto&p=probes[v8_cursor];if(p.fill<0||p.fill>=d)break;if(p.fill==v8_last_fill)continue;
   auto pkt=past(p);v8_delta->step(pkt,label);v8_delta->apply_slots(pkt);v8_last_fill=p.fill;++v8_delta->committed;++tlv8delta::commits;
  }
  auto scratch=std::make_unique<tlv8delta::State>(*v8_delta);
  int last=v8_last_fill;
  for(size_t i=v8_cursor;i<probes.size();++i){auto&p=probes[i];if(p.fill<0||p.fill>d)break;if(p.fill==last)continue;last=p.fill;auto pkt=past(p);scratch->step(pkt,label);scratch->apply_slots(pkt);++tlv8delta::speculative;}
  scratch->reset_slots(month);
  std::array<float,96>pp{};std::copy(y.begin()+314,y.end(),pp.begin());
  auto pkt=pack(d,d+1,z,out,pp.data(),false);std::array<float,96> res{};
  scratch->step(pkt,label,res.data());
  for(int mode=0;mode<2;mode++){int off=211*mode;auto*r=res.data()+48*mode;auto base=pkt.parents[mode][0];
   for(int v=0;v<2;v++){int k=32+4*v;double sc=out[off+203+v];r[k]=-1;if(base.side>=0){r[k]=sc>0?1-base.side:base.side;r[k+1]=float(sc);}k=40+4*v;if(m==1){r[k]=base.side;r[k+1]=base.score;r[k+2]=base.actual;r[k+3]=base.virt;}else{double score=out[off+205+v];r[k]=-1;r[k+1]=float(score);if(score>=out[off+209+v])for(auto slot:scratch->slots[2*mode+v])if(slot<q[d].t){r[k]=out[off+207+v];break;}}}
  }
  std::copy(res.begin(),res.end(),out.begin()+424);
  ++tlv8delta::calls;tlv8delta::avoided_rows+=v8_delta->committed;
  if(const char* check=std::getenv("TL_V8_DELTA_PARITY");check&&check[0]=='1'){
   V8 oracle=out;compute_v8_reference(q,d,z,y,oracle);
   if(std::memcmp(oracle.data()+424,out.data()+424,96*sizeof(double)))throw std::logic_error("V8 delta policy mismatch at received decision "+std::to_string(d));
   ++tlv8delta::parity_checks;
  }
 }
'''
s=s[:start]+ref+new+s[end:];p.unlink();p.write_text(s)
e=P/'engine_aovl.cpp';s=e.read_text();s+=r'''
extern "C" int hg_policy_delta_stats(void*p,int64_t*out){
 if(!p||!out)return 0;out[0]=tlv8delta::calls;out[1]=tlv8delta::commits;out[2]=tlv8delta::speculative;out[3]=tlv8delta::avoided_rows;out[4]=tlv8delta::parity_checks;out[5]=tlv8delta::released_labels;return 1;
}
''';e.unlink();e.write_text(s)

#pragma once
#include <memory>
#include "tl_v67_steps_generated.hpp"
namespace tlv67delta {
template<class R> struct Pending {R row;int side;};
struct P6 {tlv6::Row row{};tlv6::Feature feature{};int bundle=-1;};
struct P7 {tlv7::Row row{};std::array<tlv7::Heads,2> heads{};std::array<tlv7::Out,2> parent{};int bundle=-1;};
template<class State,class Event> struct Lane {
 State state{}; std::deque<Event> pending;
 std::array<int64_t,3> slots{-1,-1,-1};
 void new_bundle(bool reset){pending.clear();slots.fill(-1);if(reset)state=State{};}
};
using E6=Pending<tlv6::Row>;
struct S6 {tlv6::Row row;int side;tlv6::Feature feature;};
struct S7 {tlv7::Row row;int side;tlv7::Heads head;};
inline void emit(int32_t side,float score,float actual,float virt,float*&o){if(o){*o++=side;*o++=score;*o++=actual;*o++=virt;}}
struct State6 {
 std::array<Lane<tlv6::Book,E6>,9> basic{};
 std::array<Lane<tlv6::StreamBook,S6>,7> stream{};
 std::array<int64_t,3> base_slots{-1,-1,-1};
 int bundle=-1;uint64_t committed=0;
 void reset(int m){if(m==bundle)return;bundle=m;base_slots.fill(-1);for(auto&l:basic)l.new_bundle(true);for(auto&l:stream)l.new_bundle(true);}
 template<class Label> void step(P6 p,double threshold,bool research,Label&&label,float*out=nullptr){
  reset(p.bundle);auto&r=p.row;
  if(r.p[1+r.base_side]>=threshold){for(auto&s:base_slots)if(s<r.dt){if(r.t-r.dt>2000)s=r.dt+2000;else{r.sel=1;s=r.t+30000;}break;}}
  for(int k=0;k<9;k++){
   auto&l=basic[k];auto&policy=tlv6::policies[k];
   while(!l.pending.empty()&&l.pending.front().row.t+32000<=r.dt){auto e=l.pending.front();l.pending.pop_front();label(e.row.f,e.row.valid,e.row.y);tlv6::learn(l.state,e.row,e.side,r.dt);}
   auto a=tlv6::basic_step(l.state,l.slots.data(),r,policy);if(a.side>=0&&policy.type>=3)l.pending.push_back({r,a.side});
   emit(a.side,a.score,a.actual,a.virt,out);
  }
  for(int k=0;k<7;k++){
   auto&l=stream[k];
   while(!l.pending.empty()&&l.pending.front().row.t+32000<=r.dt){auto e=l.pending.front();l.pending.pop_front();label(e.row.f,e.row.valid,e.row.y);tlv6::update(l.state,e.row,e.feature,e.side,r.dt);}
   auto a=tlv6::stream_step(l.state,l.slots.data(),r,p.feature,k);if(research&&a.side>=0)l.pending.push_back({r,a.side,p.feature});
   emit(a.side,a.score,a.actual,a.virt,out);
  }
 }
};
struct State7 {
 std::array<Lane<tlv7::Memory,S7>,24> lanes{};
 int bundle=-1;uint64_t committed=0;
 template<class Label> void step(const P7&p,Label&&label,float*out=nullptr){
  if(bundle!=p.bundle){bundle=p.bundle;for(auto&l:lanes)l.new_bundle(false);}
  auto&r=p.row;
  for(int mode=0;mode<2;mode++)for(int k=0;k<12;k++){
   auto& l=lanes[mode*12+k];auto&pol=tlv7::pol[k];
   while(!l.pending.empty()&&l.pending.front().row.t+32000<=r.dt){auto e=l.pending.front();l.pending.pop_front();label(e.row.f,e.row.valid,e.row.y);tlv7::learn(l.state,e.row,e.head,e.side,r.dt);}
   const auto&h=p.heads[mode];auto a=tlv7::step(l.state,l.slots.data(),r,h,p.parent[mode],p.parent[1],pol);
   if(a.side>=0&&pol.type>=6)l.pending.push_back({r,a.side,h});
   emit(a.side,a.score,a.actual,a.virt,out);
  }
 }
};
// Original source clock may lead the actual decision by one ordinal. Only
// commit fills strictly below current d. A clone must have independent state.
template<class S> struct Cursor {
 std::shared_ptr<S> persistent;size_t pos=0;int last=-1;uint64_t calls=0,rows=0,commits=0,checks=0;
 template<class Probes,class Pack,class Step>
 std::unique_ptr<S> advance(const Probes&probes,int d,Pack&&pack,Step&&step){
  if(!persistent)persistent=std::make_shared<S>();
  else if(!persistent.unique())persistent=std::make_shared<S>(*persistent);
  if(last>d)throw std::logic_error("source policy committed frontier reversal");
  for(;pos<probes.size();++pos){auto&p=probes[pos];if(p.fill<0||p.fill>=d)break;if(p.fill==last)continue;step(*persistent,pack(p));last=p.fill;++persistent->committed;++commits;}
  auto tmp=std::make_unique<S>(*persistent);int prior=last;
  for(size_t i=pos;i<probes.size();++i){auto&p=probes[i];if(p.fill<0||p.fill>d)break;if(p.fill==prior)continue;step(*tmp,pack(p));prior=p.fill;}
  ++calls;rows+=persistent->committed;return tmp;
 }
};
inline uint64_t stats[8]{};
}

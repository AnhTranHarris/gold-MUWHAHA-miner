#pragma once
// Generated source bodies supply all original V8 router and expert equations.
#include <memory>
#include <fstream>
#include <iostream>
#include "tl_v8_steps_generated.hpp"
namespace tlv8delta {
using Row=tlv8router::Row;
struct Packet {
 Row row{};
 std::array<tlv8router::Pred,2> head{};
 tlv8experts::Feature feature{};
 std::array<std::array<tlv8router::Out,4>,2> parents{};
 int bundle=-1;
 std::array<std::array<double,2>,2> score{},threshold{};
};
struct State {
 std::array<std::array<tlv8router::Engine,6>,2> routers{};
 std::array<std::array<tlv8experts::Experts,2>,2> experts{};
 std::array<std::array<int64_t,3>,4> slots{};
 int bundle=-1;
 uint64_t committed=0;
 State(){for(auto&s:slots)s.fill(-1);}
 void reset_slots(int m){
  if(bundle!=m){bundle=m;for(auto&s:slots)s.fill(-1);}
 }
 // label callback resolves only due witnesses from the original received tape.
 template<class Label> void step(const Packet&p,Label&& label,float*result=nullptr){
  int m=p.bundle%12+1;
  for(int mode=0;mode<2;mode++){
   float* out=result?result+48*mode:nullptr;
   for(int k=0;k<6;k++){
    auto& mem=routers[mode][k];
    for(auto& ev:mem.pending){
     if(ev.r.t+32000>p.row.dt)break;
     label(ev.r.f,ev.r.valid,ev.r.y);
    }
    auto o=tlv8router::step(mem,p.row,p.head[mode],p.parents[mode][0],m,k);
    if(out){out[4*k]=o.side;out[4*k+1]=o.score;out[4*k+2]=o.actual;out[4*k+3]=o.virt;}
   }
   tlv8experts::Row r{};static_assert(sizeof(r)==sizeof(p.row));std::memcpy(&r,&p.row,sizeof(r));
   tlv8experts::Pred h{};std::memcpy(&h,&p.head[mode],sizeof(h));
   std::array<tlv8experts::Out,4> b{};for(int k=0;k<4;k++){const auto&a=p.parents[mode][k];b[k]={a.side,a.score,a.actual,a.virt};}
   for(int k=0;k<2;k++){
    auto& mem=experts[mode][k];
    for(auto& ev:mem.pending){
     if(ev.t+32000>p.row.dt)break;
     label(ev.f,ev.valid,ev.y);
    }
    auto o=tlv8experts::step(mem,r,h,p.feature,b,m,k);
    if(out){out[24+4*k]=o.side;out[25+4*k]=o.score;out[26+4*k]=o.actual;out[27+4*k]=o.virt;}
   }
  }
 }
 void apply_slots(const Packet&p){
  reset_slots(p.bundle);if(p.bundle%12+1<=1)return;
  for(int mode=0;mode<2;mode++)for(int v=0;v<2;v++){
   if(p.score[mode][v]<p.threshold[mode][v])continue;
   for(auto& slot:slots[2*mode+v])if(slot<p.row.dt){slot=p.row.t-p.row.dt>2000?p.row.dt+2000:p.row.t+30000;break;}
  }
 }
};
inline uint64_t calls=0,commits=0,speculative=0,avoided_rows=0,parity_checks=0,released_labels=0;
}

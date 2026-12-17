#pragma once
#include "event_clock.hpp"
#include "virtual_features.hpp"
#include <deque>
#include <array>
#include <algorithm>
#include <cmath>
#include <stdexcept>
// Native forward-only state. No outcome or reference fields.
struct MarketRuntime {
 static constexpr int NF=124;
 Engine memory; Flow flow;EventClock event;
 std::deque<Quote> history;I base=0,ord=-1,start=0,last=0,lastanchor=0;int lastmid=0;bool pending=false;
 std::array<I,9> ptr{};std::array<double,3> ew{};
 static constexpr I hs[9]={250,1000,3000,8000,15000,30000,60000,120000,300000};
 void observe(Quote q){bool gap=ord>=0&&q.t-memory.now.t>MAX_GAP;Quote prev=memory.now;++ord;
  if(gap){history.clear();base=start=ord;ptr.fill(ord);ew.fill(0.);pending=false;lastanchor=0;event.reset();}
  memory.observe(q);flow.observe(q);history.push_back(q);
  if(pending){memory.add();pending=false;}
  if(ord>start){double change=std::abs(q.b+q.a-prev.b-prev.a)/200.;for(int h=0;h<3;++h)ew[h]+=(change-ew[h])*(h==0?.15:h==1?.025:.003);}
  // Retain one quote at/before the longest lookback; advance old cursors on eviction.
  while(history.size()>1&&history[1].t<=q.t-hs[8]){history.pop_front();++base;}for(auto&v:ptr)v=std::max(v,base);
 }
 struct Snapshot{I t;int channel;std::array<float,NF>x;};
 // Caller supplies an observed quote-group boundary. In live MT5 an ordinal-level adapter
 // must be validated separately; never synthesize a fill at this quote.
 bool snapshot(Snapshot& s,bool allow_event=true){const auto q=memory.now;I t=q.t;int mid=q.a+q.b;bool renewal=t/2000!=last/2000;bool shock=t-last>=500&&std::abs(mid-lastmid)>=100;bool anchor=t/2000!=lastanchor/2000;if(anchor){pending=true;lastanchor=t;}
  bool native=(renewal||shock)&&t-at(start<base?base:start).t>=3000; // start may have been evicted only after 5 minutes
  bool extra=event.observe(flow);if(native){last=t;lastmid=mid;}if(!native&&(!allow_event||!extra))return false;s={};s.t=t;s.channel=native?0:1;auto&x=s.x;
  for(int h=0;h<9;++h){while(ptr[h]<ord&&at(ptr[h]+1).t<=t-hs[h])++ptr[h];auto p=at(ptr[h]);x[h]=float(mid-p.a-p.b)/200.f;x[9+h]=float(ord-ptr[h])/(1.f+float(t-p.t)/1000.f);x[18+h]=float(q.a-q.b-p.a+p.b)/100.f;}
  x[27]=(q.a-q.b)/100.f;for(int h=0;h<3;++h)x[28+h]=ew[h];x[31]=float(t%86400000)/86400000.f;virtual_state(memory,x.data()+32);auto f=flow.features();std::copy(f.begin(),f.end(),x.begin()+64);return true;
 }
 const Quote& at(I i)const{return history.at(size_t(i-base));}
};
